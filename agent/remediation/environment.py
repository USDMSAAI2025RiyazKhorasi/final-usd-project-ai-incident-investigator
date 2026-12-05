"""Where approved actions run.

SimulatedEnvironment  stands in for the system behind a snapshot. It knows the true
                      cause (it is the world, not the investigator) and resolves the
                      incident only when the action is the correct fix.
DockerEnvironment     drives the real Docker Compose stack: restarts, rollbacks via the
                      target app's admin API, scaling, and verification via Alertmanager
                      and Prometheus.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

METRIC_QUERIES = {
    "HighErrorRate": (
        'sum(rate(http_requests_total{service="{service}",status="5xx"}[1m])) / '
        'sum(rate(http_requests_total{service="{service}"}[1m]))'
    ),
    "HighLatency": (
        'max(http_request_duration_seconds{service="{service}",quantile="0.95"})'
    ),
    "HighMemory": 'max(container_memory_bytes{service="{service}"})',
    "ServiceUnhealthy": 'min(disk_free_bytes{service="{service}"})',
}
BASELINE_LOOKBACK_SECONDS = 900
BASELINE_WINDOW_SECONDS = 60
BASELINE_SIGMA = 8
BASELINE_RELATIVE_FLOOR = 0.05
BASELINE_ABSOLUTE_FLOOR = 1e-6
VERIFICATION_POLL_SECONDS = 15
VERIFICATION_STABLE_SAMPLES = 3
DEFAULT_APP_PORTS = {
    "gateway": 8000,
    "orders": 8001,
    "payments": 8002,
    "inventory": 8003,
    "notifications": 8004,
}


def _app_ports() -> dict[str, int]:
    configured = os.environ.get("AII_LIVE_APP_PORTS")
    if not configured:
        return DEFAULT_APP_PORTS.copy()
    try:
        ports = json.loads(configured)
    except json.JSONDecodeError as error:
        raise ValueError("AII_LIVE_APP_PORTS must be a JSON object of service ports") from error
    if not isinstance(ports, dict) or set(ports) != set(DEFAULT_APP_PORTS):
        raise ValueError(f"AII_LIVE_APP_PORTS must define exactly: {', '.join(DEFAULT_APP_PORTS)}")
    if any(type(port) is not int or not 1 <= port <= 65535 for port in ports.values()):
        raise ValueError("AII_LIVE_APP_PORTS values must be integer ports from 1 to 65535")
    return ports


class SimulatedEnvironment:
    def __init__(self, snapshot_dir: str | Path):
        d = Path(snapshot_dir)
        truth = yaml.safe_load((d / "scenario.yaml").read_text())["ground_truth"]
        self.fix = (truth["correct_fix"]["action"], truth["correct_fix"]["target"])
        self.services: dict[str, dict] = {}
        for dep in json.loads((d / "deploys.json").read_text()):
            s = self.services.setdefault(dep["service"], {"deploys": []})
            s["deploys"].append(dep["id"])
        for svc in ("redis", "postgres"):
            self.services.setdefault(svc, {"deploys": []})
        self.replicas = {s: 1 for s in self.services}
        self.firing = True
        self.applied: list[tuple] = []

    # test hooks: change the world between approval and execution
    def redeploy(self, service: str, deploy_id: str) -> None:
        self.services[service]["deploys"].append(deploy_id)

    def remove(self, service: str) -> None:
        self.services.pop(service, None)

    def clear_alert(self) -> None:
        self.firing = False

    def state(self, service: str) -> dict | None:
        s = self.services.get(service)
        if s is None:
            return None
        deps = s["deploys"]
        return {"deploy_id": deps[-1] if deps else None, "previous_deploy_id": deps[-2] if len(deps) > 1 else None,
                "replicas": self.replicas.get(service, 1)}

    def alert_firing(self) -> bool:
        return self.firing

    def apply(self, action: str, target: str, params: dict) -> dict:
        self.applied.append((action, target, params))
        if action == "scale":
            self.replicas[target] = params.get("replicas", self.replicas.get(target, 1) + 1)
        if action == "rollback":
            self.services[target]["deploys"].append(params.get("to_deploy") or "rollback")
        if (action, target) == self.fix:
            self.firing = False
        return {"applied": action, "target": target}

    def verify(self, proposal) -> dict:
        ok = not self.firing
        return {"resolved": ok, "alert_cleared": ok, "metric_in_band": ok, "checked_after_s": 300}


class DockerEnvironment:
    """Live stack. Requires docker compose and the stack from infra/docker-compose.yml."""

    def __init__(self, compose_file: str | None = None, alertname: str | None = None,
                 alert_service: str | None = None, verification_s: int = 300,
                 alert_started_at: str | None = None):
        compose_file = compose_file or os.environ.get("AII_LIVE_COMPOSE_FILE", "infra/docker-compose.yml")
        project = os.environ.get("AII_LIVE_COMPOSE_PROJECT")
        self.compose = ["docker", "compose"]
        if project:
            self.compose.extend(["--project-name", project])
        self.compose.extend(["-f", compose_file])
        self.am = os.environ.get("ALERTMANAGER_URL", "http://localhost:9093").rstrip("/")
        self.prom = os.environ.get("PROMETHEUS_URL", "http://localhost:9090").rstrip("/")
        self.deploy_log = Path(os.environ.get("DEPLOY_LOG", "results/live/deploys.jsonl"))
        self.alertname, self.alert_service = alertname, alert_service
        self.alert_started_at, self.verification_s = alert_started_at, verification_s
        self.app_port = _app_ports()
        self.metric_query = self._metric_query()
        self.baseline: dict | None = None
        self.baseline_error: str | None = None
        try:
            if not self.alert_started_at:
                raise ValueError("alert start time is required to capture the pre-incident metric baseline")
            alert_time = self._timestamp(self.alert_started_at)
            start = alert_time - BASELINE_LOOKBACK_SECONDS
            end = start + BASELINE_WINDOW_SECONDS
            values = self._query_range(self.metric_query, start, end)
            if len(values) < 3:
                raise ValueError(f"baseline query returned only {len(values)} samples")
            mean = sum(values) / len(values)
            variance = sum((value - mean) ** 2 for value in values) / len(values)
            deviation = max(math.sqrt(variance), BASELINE_RELATIVE_FLOOR * abs(mean),
                            BASELINE_ABSOLUTE_FLOOR)
            band = BASELINE_SIGMA * deviation
            self.baseline = {
                "mean": mean,
                "lower": mean - band,
                "upper": mean + band,
                "samples": len(values),
                "start": start,
                "end": end,
            }
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, RuntimeError) as error:
            self.baseline_error = str(error)

    @staticmethod
    def _timestamp(value: str) -> float:
        from datetime import datetime

        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()

    def _metric_query(self) -> str:
        if self.alertname not in METRIC_QUERIES or not self.alert_service:
            raise ValueError(f"no verification metric is configured for alert {self.alertname!r}")
        service = self.alert_service.replace("\\", "\\\\").replace('"', '\\"')
        return METRIC_QUERIES[self.alertname].replace("{service}", service)

    def _prometheus_get(self, endpoint: str, params: dict) -> dict:
        query = urllib.parse.urlencode(params)
        with urllib.request.urlopen(f"{self.prom}/api/v1/{endpoint}?{query}", timeout=15) as response:
            result = json.loads(response.read())
        if result.get("status") != "success":
            raise RuntimeError(f"Prometheus query failed: {result.get('error', 'unknown error')}")
        return result

    def _query_range(self, query: str, start: float, end: float) -> list[float]:
        result = self._prometheus_get(
            "query_range", {"query": query, "start": start, "end": end, "step": "5s"}
        )["data"]["result"]
        if len(result) > 1:
            raise ValueError("verification baseline query returned multiple series")
        if not result:
            return []
        return [float(value) for _, value in result[0].get("values", []) if math.isfinite(float(value))]

    def _query_instant(self, query: str) -> float | None:
        result = self._prometheus_get("query", {"query": query})["data"]["result"]
        if len(result) > 1:
            raise ValueError("verification metric query returned multiple series")
        if not result:
            return None
        value = float(result[0]["value"][1])
        return value if math.isfinite(value) else None

    def _sh(self, *args: str) -> str:
        return subprocess.run([*self.compose, *args], check=True, capture_output=True, text=True).stdout

    def _deploys(self, service: str) -> list[dict]:
        if not self.deploy_log.exists():
            return []
        return [d for d in map(json.loads, self.deploy_log.read_text().splitlines()) if d["service"] == service]

    def state(self, service: str) -> dict | None:
        try:
            rows = [json.loads(l) for l in self._sh("ps", "--format", "json", service).splitlines() if l.strip()]
        except subprocess.CalledProcessError:
            return None
        if not rows:
            return None
        deps = self._deploys(service)
        return {"deploy_id": deps[-1]["id"] if deps else None,
                "previous_deploy_id": deps[-2]["id"] if len(deps) > 1 else None, "replicas": len(rows)}

    def alert_firing(self) -> bool:
        with urllib.request.urlopen(f"{self.am}/api/v2/alerts?active=true", timeout=10) as r:
            alerts = json.loads(r.read())
        return any(a["labels"].get("alertname") == self.alertname and
                   a["labels"].get("service") == self.alert_service for a in alerts)

    def apply(self, action: str, target: str, params: dict) -> dict:
        if action == "restart":
            self._sh("restart", target)
        elif action == "scale":
            self._sh("up", "-d", "--no-recreate", "--scale", f"{target}={params.get('replicas', 2)}", target)
        elif action == "rollback":
            port = self.app_port.get(target)
            req = urllib.request.Request(f"http://localhost:{port}/admin/rollback", data=b"{}", method="POST",
                                         headers={"content-type": "application/json"})
            urllib.request.urlopen(req, timeout=10).read()
        return {"applied": action, "target": target}

    def verify(self, proposal) -> dict:
        checked_at = time.monotonic()
        alert_cleared = False
        metric_value = None
        metric_error = self.baseline_error
        stable_samples = 0

        if self.baseline is None:
            return {
                "resolved": False,
                "alert_cleared": not self.alert_firing(),
                "metric_in_band": False,
                "metric_error": self.baseline_error or "pre-incident metric baseline is unavailable",
                "checked_after_s": 0,
            }

        while True:
            alert_cleared = not self.alert_firing()
            try:
                metric_value = self._query_instant(self.metric_query)
                metric_error = None
            except (urllib.error.URLError, TimeoutError, ValueError, KeyError, RuntimeError) as error:
                metric_error = str(error)
                metric_value = None

            in_band = (
                metric_value is not None
                and self.baseline["lower"] <= metric_value <= self.baseline["upper"]
            )
            stable_samples = stable_samples + 1 if in_band else 0
            elapsed = time.monotonic() - checked_at
            if alert_cleared and stable_samples >= VERIFICATION_STABLE_SAMPLES:
                return {
                    "resolved": True,
                    "alert_cleared": True,
                    "metric_in_band": True,
                    "metric": self.alertname,
                    "metric_value": metric_value,
                    "baseline": self.baseline,
                    "stable_samples": stable_samples,
                    "checked_after_s": round(elapsed, 1),
                }
            if elapsed >= self.verification_s:
                break
            time.sleep(min(VERIFICATION_POLL_SECONDS, self.verification_s - elapsed))

        return {
            "resolved": False,
            "alert_cleared": alert_cleared,
            "metric_in_band": stable_samples >= VERIFICATION_STABLE_SAMPLES,
            "metric": self.alertname,
            "metric_value": metric_value,
            "baseline": self.baseline,
            "stable_samples": stable_samples,
            "metric_error": metric_error,
            "checked_after_s": round(time.monotonic() - checked_at, 1),
        }
