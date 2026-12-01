"""Read-only preflight and status checks for the isolated live remediation study."""
from __future__ import annotations

import argparse
import json
import math
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

from agent.remediation.environment import METRIC_QUERIES

ROOT = Path(__file__).resolve().parents[1]
COMPOSE_FILE = ROOT / "infra" / "docker-compose.yml"
ENV_FILE = ROOT / "infra" / "remediation-study.env"
MANIFEST_FILE = ROOT / "eval" / "live_remediation_manifest.yaml"
PROJECT = "aii-remediation-study"
COMPOSE_SERVICES = {
    "gateway", "orders", "payments", "inventory", "notifications", "mockbank", "loadgen",
    "postgres", "redis", "prometheus", "alertmanager", "loki", "promtail", "grafana",
}
ADDITIONAL_PORT_SETTINGS = {
    "mockbank": "AII_LIVE_MOCKBANK_PORT",
    "postgres": "AII_LIVE_POSTGRES_PORT",
    "prometheus": "AII_LIVE_PROMETHEUS_PORT",
    "alertmanager": "AII_LIVE_ALERTMANAGER_PORT",
    "loki": "AII_LIVE_LOKI_PORT",
    "grafana": "AII_LIVE_GRAFANA_PORT",
    "investigator API": "AII_LIVE_BACKEND_PORT",
}
EXPECTED_CASES = {
    "cpu_saturation": {"targets": {"inventory", "payments"}, "alert": "HighLatency", "cleanup": "restart"},
    "bad_config_deploy": {"targets": {"orders", "payments"}, "alert": "HighErrorRate", "cleanup": "rollback"},
    "buggy_code_deploy": {"targets": {"gateway"}, "alert": "HighErrorRate", "cleanup": "rollback"},
}
PORT_SETTINGS = {
    "gateway": "AII_LIVE_GATEWAY_PORT",
    "orders": "AII_LIVE_ORDERS_PORT",
    "payments": "AII_LIVE_PAYMENTS_PORT",
    "inventory": "AII_LIVE_INVENTORY_PORT",
    "notifications": "AII_LIVE_NOTIFICATIONS_PORT",
}


class PreflightError(RuntimeError):
    pass


def read_settings() -> dict[str, str]:
    if not ENV_FILE.is_file():
        raise PreflightError(f"study settings are missing: {ENV_FILE}")
    values: dict[str, str] = {}
    for line_number, raw in enumerate(ENV_FILE.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise PreflightError(f"invalid study setting on line {line_number}")
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if not key or key in values:
            raise PreflightError(f"empty or duplicate study setting on line {line_number}")
        values[key] = value
    return values


def validate_manifest() -> list[dict]:
    try:
        manifest = yaml.safe_load(MANIFEST_FILE.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise PreflightError(f"cannot read the preregistered manifest: {error}") from error
    if not isinstance(manifest, dict):
        raise PreflightError("the preregistered manifest must be a mapping")
    trials = manifest.get("trials")
    if manifest.get("protocol") != "live-remediation-v1" or not isinstance(trials, list) or len(trials) != 15:
        raise PreflightError("the manifest must use live-remediation-v1 and contain exactly 15 trials")
    seen: set[str] = set()
    counts = {fault: 0 for fault in EXPECTED_CASES}
    for trial in trials:
        if not isinstance(trial, dict):
            raise PreflightError("each manifest trial must be a mapping")
        trial_id = trial.get("id")
        if not isinstance(trial_id, str) or not trial_id or trial_id in seen:
            raise PreflightError("manifest trial IDs must be unique non-empty strings")
        seen.add(trial_id)
        expected = EXPECTED_CASES.get(trial.get("fault"))
        if (expected is None or trial.get("service") not in expected["targets"]
                or trial.get("alert") != expected["alert"] or trial.get("cleanup") != expected["cleanup"]
                or trial.get("intensity") not in {"low", "medium"}):
            raise PreflightError(f"trial {trial_id} has an unsupported fault/alert/cleanup combination")
        counts[trial["fault"]] += 1
    if set(counts) != {trial["fault"] for trial in trials} or any(count != 5 for count in counts.values()):
        raise PreflightError("the protocol requires five trials for each preregistered fault family")
    return trials


def port_map(settings: dict[str, str]) -> dict[str, int]:
    try:
        ports = {service: int(settings[name]) for service, name in PORT_SETTINGS.items()}
    except (KeyError, ValueError) as error:
        raise PreflightError("study settings must define valid host ports for all target services") from error
    if any(not 1 <= port <= 65535 for port in ports.values()) or len(set(ports.values())) != len(ports):
        raise PreflightError("study service host ports must be unique integers from 1 to 65535")
    return ports


def _validate_settings(settings: dict[str, str]) -> dict[str, int]:
    if settings.get("AII_LIVE_BIND_IP") != "127.0.0.1":
        raise PreflightError("study host ports must bind to loopback (127.0.0.1)")
    if settings.get("AII_LIVE_SCOPE") != "remediation":
        raise PreflightError("study containers must use the dedicated remediation label")
    if settings.get("AII_LIVE_DEPLOY_DIR") != "../results/live-remediation":
        raise PreflightError("deployment records must use results/live-remediation")
    config_dirs = {
        "AII_LIVE_PROMETHEUS_CONFIG_DIR": "prometheus-remediation",
        "AII_LIVE_ALERTMANAGER_CONFIG_DIR": "alertmanager-remediation",
        "AII_LIVE_PROMTAIL_CONFIG_DIR": "loki-remediation",
    }
    for setting, directory in config_dirs.items():
        expected = COMPOSE_FILE.parent / directory
        configured = settings.get(setting)
        if (configured is None
                or (COMPOSE_FILE.parent / configured).resolve() != expected.resolve()
                or not (expected / {"prometheus-remediation": "prometheus.yml",
                                    "alertmanager-remediation": "alertmanager.yml",
                                    "loki-remediation": "promtail.yml"}[directory]).is_file()):
            raise PreflightError(f"{setting} must point to the checked-in isolated configuration")
    ports = port_map(settings)
    all_ports = dict(ports)
    try:
        for service, name in ADDITIONAL_PORT_SETTINGS.items():
            all_ports[service] = int(settings[name])
    except (KeyError, ValueError) as error:
        raise PreflightError("study settings must define valid unique monitoring and backend ports") from error
    if (any(not 1 <= port <= 65535 for port in all_ports.values())
            or len(set(all_ports.values())) != len(all_ports)):
        raise PreflightError("all study host ports must be unique integers from 1 to 65535")
    return all_ports


def _check_ports(ports: dict[str, int]) -> None:
    for service, port in ports.items():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            try:
                listener.bind(("127.0.0.1", port))
            except OSError as error:
                raise PreflightError(f"study port {port} for {service} is unavailable: {error}") from error


def run_preflight() -> list[dict]:
    if Path.cwd().resolve() != ROOT:
        raise PreflightError(f"run preflight from the repository root: {ROOT}")
    settings = read_settings()
    if PROJECT == "infra" or settings.get("AII_LIVE_SCOPE") != "remediation":
        raise PreflightError("refusing to target the shared infra Compose project or scope")
    ports = _validate_settings(settings)
    _check_ports(ports)
    trials = validate_manifest()
    command = [
        "docker", "compose", "--env-file", str(ENV_FILE), "--project-name", PROJECT,
        "-f", str(COMPOSE_FILE), "config", "--quiet",
    ]
    try:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    except FileNotFoundError as error:
        raise PreflightError("Docker Compose v2 is required for configuration validation") from error
    if result.returncode:
        detail = result.stderr.strip() or result.stdout.strip()
        raise PreflightError(f"isolated Compose configuration is invalid: {detail}")
    return trials


def _get_json(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        raise PreflightError(f"health request failed for {url}: {error}") from error


def _assert_running_study_project() -> None:
    command = [
        "docker", "compose", "--env-file", str(ENV_FILE), "--project-name", PROJECT,
        "-f", str(COMPOSE_FILE),
    ]
    try:
        services = subprocess.run(
            [*command, "ps", "--services", "--filter", "status=running"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
        containers = subprocess.run(
            [*command, "ps", "--quiet"],
            cwd=ROOT, capture_output=True, text=True, check=False,
        )
    except FileNotFoundError as error:
        raise PreflightError("Docker Compose v2 is required to verify the running study project") from error
    if services.returncode or containers.returncode:
        detail = services.stderr.strip() or containers.stderr.strip()
        raise PreflightError(f"cannot inspect the isolated Compose project: {detail}")
    running_services = set(services.stdout.splitlines())
    container_ids = containers.stdout.splitlines()
    if running_services != COMPOSE_SERVICES or len(container_ids) != len(COMPOSE_SERVICES):
        raise PreflightError(
            f"study project {PROJECT} is incomplete: running services are "
            f"{', '.join(sorted(running_services)) or 'none'}"
        )
    inspected = subprocess.run(
        ["docker", "inspect", "--format={{ index .Config.Labels \"com.docker.compose.project\" }}",
         *container_ids],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if inspected.returncode or set(inspected.stdout.splitlines()) != {PROJECT}:
        raise PreflightError("running containers do not all belong to the isolated study project")


def run_status() -> None:
    settings = read_settings()
    _validate_settings(settings)
    _assert_running_study_project()
    ports = port_map(settings)
    backend_port = int(settings["AII_LIVE_BACKEND_PORT"])
    prometheus_port = int(settings["AII_LIVE_PROMETHEUS_PORT"])
    alertmanager_port = int(settings["AII_LIVE_ALERTMANAGER_PORT"])
    loki_port = int(settings["AII_LIVE_LOKI_PORT"])
    grafana_port = int(settings["AII_LIVE_GRAFANA_PORT"])
    checks = [
        ("investigator API", f"http://127.0.0.1:{backend_port}/health"),
        ("Prometheus", f"http://127.0.0.1:{prometheus_port}/-/ready"),
        ("Alertmanager", f"http://127.0.0.1:{alertmanager_port}/-/ready"),
        ("Loki", f"http://127.0.0.1:{loki_port}/ready"),
        ("Grafana", f"http://127.0.0.1:{grafana_port}/api/health"),
    ]
    for service, port in ports.items():
        checks.append((service, f"http://127.0.0.1:{port}/health"))
    for name, url in checks:
        if name == "investigator API" and not _get_json(url).get("ok"):
            raise PreflightError("investigator API health endpoint did not report ok")
        if name != "investigator API":
            _get_text(url)
        print(f"ready: {name}")

    alertmanager = f"http://127.0.0.1:{alertmanager_port}"
    active_alerts = _get_json(f"{alertmanager}/api/v2/alerts?active=true")
    firing = [
        alert.get("labels", {}).get("alertname", "unknown")
        for alert in active_alerts
        if alert.get("status", {}).get("state") == "active"
    ]
    if firing:
        raise PreflightError(f"study stack has active alerts before a trial: {', '.join(firing)}")
    print("ready: no active alerts")

    prometheus = f"http://127.0.0.1:{prometheus_port}"
    now = time.time()
    for trial in validate_manifest():
        query = METRIC_QUERIES[trial["alert"]].replace("{service}", trial["service"])
        params = urllib.parse.urlencode({
            "query": query,
            "start": now - 900,
            "end": now - 840,
            "step": "5s",
        })
        data = _get_json(f"{prometheus}/api/v1/query_range?{params}")
        results = data.get("data", {}).get("result", [])
        if len(results) != 1:
            raise PreflightError(f"baseline not ready for {trial['id']}: expected one metric series")
        samples = [float(value) for _, value in results[0].get("values", [])]
        if len(samples) < 3 or not all(math.isfinite(value) for value in samples):
            raise PreflightError(f"baseline not warm for {trial['id']}: fewer than three valid samples")
    print("ready: Prometheus has a pre-incident metric window for all 15 trials")


def _get_text(url: str) -> str:
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError) as error:
        raise PreflightError(f"health request failed for {url}: {error}") from error


def run_backend() -> None:
    settings = read_settings()
    _validate_settings(settings)
    ports = port_map(settings)
    env = os.environ.copy()
    env.update(settings)
    env.update({
        "AII_LIVE_COMPOSE_PROJECT": PROJECT,
        "AII_LIVE_COMPOSE_FILE": str(COMPOSE_FILE),
        "AII_LIVE_APP_PORTS": json.dumps(ports),
        "ALERTMANAGER_URL": f"http://127.0.0.1:{settings['AII_LIVE_ALERTMANAGER_PORT']}",
        "PROMETHEUS_URL": f"http://127.0.0.1:{settings['AII_LIVE_PROMETHEUS_PORT']}",
        "DEPLOY_LOG": str(ROOT / "results" / "live-remediation" / "deploys.jsonl"),
        "AII_LIVE_RESULTS_DIR": str(ROOT / "results" / "live-remediation"),
        "AII_LIVE_INVESTIGATION_DIR": str(ROOT / "results" / "live-remediation" / "investigations"),
        "INVESTIGATOR_DATABASE_URL": "sqlite:///" + str(ROOT / "results" / "live-remediation" / "investigations.db"),
    })
    command = [
        sys.executable, "-m", "uvicorn", "backend.app:app",
        "--host", "0.0.0.0", "--port", settings["AII_LIVE_BACKEND_PORT"],
    ]
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("preflight", "status", "list-trials", "backend"))
    args = parser.parse_args()
    try:
        if args.command == "preflight":
            trials = run_preflight()
            print(f"preflight passed: isolated Compose configuration; {len(trials)} preregistered trials")
            print("No stack was started and no faults, alerts, model calls, or remediation actions were run.")
        elif args.command == "status":
            run_status()
        elif args.command == "list-trials":
            for trial in validate_manifest():
                print(f"{trial['id']}: {trial['fault']} on {trial['service']} ({trial['intensity']})")
        else:
            run_backend()
    except (PreflightError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        print(f"live-remediation {args.command} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
