import json

import pytest

from agent.remediation.environment import DockerEnvironment
from backend.app import ROOT, _configured_path
from eval import live_remediation


def test_study_manifest_has_five_repetitions_for_each_safe_fault_family():
    trials = live_remediation.validate_manifest()

    assert len(trials) == 15
    assert {fault: sum(trial["fault"] == fault for trial in trials)
            for fault in live_remediation.EXPECTED_CASES} == {
                "cpu_saturation": 5,
                "bad_config_deploy": 5,
                "buggy_code_deploy": 5,
            }


def test_preflight_refuses_the_shared_infra_project(monkeypatch):
    monkeypatch.setattr(live_remediation, "PROJECT", "infra")

    with pytest.raises(live_remediation.PreflightError, match="shared infra"):
        live_remediation.run_preflight()


def test_live_environment_uses_isolated_compose_project_and_service_ports(monkeypatch):
    ports = {"gateway": 18000, "orders": 18001, "payments": 18002,
             "inventory": 18003, "notifications": 18004}
    monkeypatch.setenv("AII_LIVE_COMPOSE_PROJECT", "aii-remediation-study")
    monkeypatch.setenv("AII_LIVE_COMPOSE_FILE", r"C:\study\infra\docker-compose.yml")
    monkeypatch.setenv("AII_LIVE_APP_PORTS", json.dumps(ports))
    monkeypatch.setattr(DockerEnvironment, "_query_range", lambda self, query, start, end: [0.1, 0.1, 0.1])

    environment = DockerEnvironment(
        alertname="HighErrorRate",
        alert_service="gateway",
        alert_started_at="2026-11-30T00:15:00Z",
    )

    assert environment.compose == [
        "docker", "compose", "--project-name", "aii-remediation-study",
        "-f", r"C:\study\infra\docker-compose.yml",
    ]
    assert environment.app_port == ports


def test_live_environment_rejects_malformed_service_port_configuration(monkeypatch):
    monkeypatch.setenv("AII_LIVE_APP_PORTS", '{"gateway": 18000}')

    with pytest.raises(ValueError, match="exactly"):
        DockerEnvironment(
            alertname="HighErrorRate",
            alert_service="gateway",
            alert_started_at="2026-11-30T00:15:00Z",
        )


def test_live_output_paths_resolve_relative_to_repository(monkeypatch):
    monkeypatch.setenv("AII_LIVE_OUTPUT_TEST", "results/live-remediation")

    assert _configured_path("AII_LIVE_OUTPUT_TEST", ROOT / "results" / "live") == (
        ROOT / "results" / "live-remediation"
    )


def test_status_fails_closed_when_prometheus_baseline_is_not_warm(monkeypatch):
    monkeypatch.setattr(live_remediation, "_assert_running_study_project", lambda: None)
    monkeypatch.setattr(live_remediation, "_get_text", lambda url: "ready")

    def get_json(url):
        if url.endswith("/health"):
            return {"ok": True}
        if "/api/v2/alerts" in url:
            return []
        return {"data": {"result": []}}

    monkeypatch.setattr(live_remediation, "_get_json", get_json)

    with pytest.raises(live_remediation.PreflightError, match="baseline not ready"):
        live_remediation.run_status()

