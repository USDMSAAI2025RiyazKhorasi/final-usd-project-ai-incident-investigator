from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import backend.app as backend_app
from agent.common import Result
from agent.gate import load_policy
from agent.remediation.approval import ApprovalService, proposal_hash
from agent.remediation.environment import SimulatedEnvironment
from agent.state import ActionProposal, ConfidenceSignals, Hypothesis, Report, Service
from backend.store import InvestigationStore
from tools.backend import SnapshotBackend


def test_sqlite_records_survive_store_restart(tmp_path):
    database = tmp_path / "investigations.db"
    url = f"sqlite:///{database.as_posix()}"
    first = InvestigationStore(url)
    original = {"id": "inv-1", "status": "awaiting_approval", "trace": [{"kind": "decision"}]}
    first.save("inv-1", original)

    restarted = InvestigationStore(url)

    assert restarted.get("inv-1") == original
    assert restarted.list() == [original]
    assert restarted.backend == "sqlite"


def test_sqlite_store_updates_existing_investigation(tmp_path):
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'investigations.db').as_posix()}")
    store.save("inv-1", {"id": "inv-1", "status": "investigating"})
    store.save("inv-1", {"id": "inv-1", "status": "closed"})

    assert store.get("inv-1") == {"id": "inv-1", "status": "closed"}
    assert len(store.list()) == 1


def test_store_rejects_unsupported_database_url():
    with pytest.raises(ValueError, match="INVESTIGATOR_DATABASE_URL"):
        InvestigationStore("mysql://localhost/incidents")


def test_backend_marks_pending_approvals_interrupted_after_restart(monkeypatch, tmp_path):
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'api.db').as_posix()}")
    store.save("inv-pending", {
        "id": "inv-pending",
        "status": "awaiting_approval",
        "key": "snapshot|sc-061",
        "created": "2026-11-25T10:00:00+00:00",
        "markdown": "Preliminary report",
    })
    monkeypatch.setattr(backend_app, "STORE", store)

    with TestClient(backend_app.app) as client:
        response = client.get("/investigations/inv-pending")
        listing = client.get("/investigations")

    assert response.status_code == 200
    assert response.json()["status"] == "interrupted"
    assert "API restarted" in response.json()["error"]
    assert listing.json()[0]["status"] == "interrupted"


def test_investigation_list_includes_live_dashboard_metrics(monkeypatch, tmp_path):
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'dashboard.db').as_posix()}")
    store.save("inv-dashboard", {
        "id": "inv-dashboard",
        "status": "awaiting_approval",
        "key": "snapshot|sc-001",
        "created": "2026-12-01T10:00:00+00:00",
        "config": "C2",
        "snapshot": "snapshots/dev/sc-001",
        "report": {
            "summary": "Database query latency increased.",
            "root_cause": {"service": "orders", "cause_type": "database_performance"},
            "gate_result": "pass",
            "proposed_action": {"action": "restart", "target": "orders", "status": "awaiting_approval"},
        },
        "usage": {
            "llm_calls": 5,
            "tool_calls": 3,
            "tokens": 1200,
            "latency_s": 12.5,
            "cost_inr": 0.04,
            "cost_usd": 0.0,
            "cost_currency": "INR",
        },
    })
    monkeypatch.setattr(backend_app, "STORE", store)
    monkeypatch.setattr(backend_app, "INV", {})

    with TestClient(backend_app.app) as client:
        response = client.get("/investigations")

    assert response.status_code == 200
    item = response.json()[0]
    assert item["cause_service"] == "orders"
    assert item["cause_type"] == "database_performance"
    assert item["action_status"] == "awaiting_approval"
    assert item["tokens"] == 1200
    assert item["cost_currency"] == "INR"
    assert "trace" not in item and "evidence" not in item


def test_backend_restores_pending_snapshot_approval_after_restart(monkeypatch, tmp_path, snapshot_dir):
    snapshot = sorted(snapshot_dir.glob("*/sc-*"))[0]
    inv_id = "inv-pending-recovery"
    database = tmp_path / "api.db"
    store = InvestigationStore(f"sqlite:///{database.as_posix()}")
    environment = SimulatedEnvironment(snapshot)
    state = environment.state("gateway")
    now = datetime.now(timezone.utc)
    proposal = ActionProposal(
        id="proposal-1",
        idempotency_key="key-1",
        action="restart",
        target=Service.gateway,
        params={},
        evidence_ids=[],
        preconditions={"deploy_id": state["deploy_id"], "replicas": state["replicas"]},
        proposed_at=now,
        expires_at=now + timedelta(minutes=15),
    )
    approvals = ApprovalService(load_policy(), backend_app.USERS, audit_path=tmp_path / "audit.jsonl")
    proposal = approvals.submit(proposal)
    hypothesis = Hypothesis(id="h1", service=Service.gateway, cause_type="code_change", description="test")
    report = Report(
        investigation_id=inv_id,
        stage="preliminary",
        root_cause=hypothesis,
        top_hypotheses=[hypothesis],
        confidence=ConfidenceSignals(),
        gate_result="pass",
        evidence_ids=[],
        open_contradictions=[],
        proposed_action=proposal,
        summary="Awaiting an approver; estimated cost ₹1.00.",
    )
    result = Result(report, [], [hypothesis], [], [], {
        "tokens": 0, "llm_calls": 0, "tool_calls": 0, "cost_usd": 0.0, "latency_s": 0.0,
    })
    alert = SnapshotBackend(snapshot).alert()["alerts"][0]

    monkeypatch.setattr(backend_app, "STORE", store)
    monkeypatch.setattr(backend_app, "OUT", tmp_path / "investigations")
    (tmp_path / "investigations" / inv_id).mkdir(parents=True)
    monkeypatch.setattr(backend_app, "INV", {
        inv_id: {
            "id": inv_id,
            "status": "awaiting_approval",
            "key": "snapshot|sc-test",
            "config": "C2",
            "snapshot": str(snapshot),
            "created": now.isoformat(),
            "alert": alert,
            "result": result,
            "approvals": approvals,
            "env_factory": lambda: SimulatedEnvironment(snapshot),
        }
    })
    backend_app._persist(backend_app.INV[inv_id])
    proposal_hash_seen = proposal_hash(proposal)
    monkeypatch.setattr(backend_app, "INV", {})

    with TestClient(backend_app.app) as client:
        restored = client.get(f"/investigations/{inv_id}")
        approval = client.post(
            f"/investigations/{inv_id}/approve",
            headers={"X-User": "alice"},
            json={"hash": proposal_hash_seen},
        )
        final = client.get(f"/investigations/{inv_id}")

    assert restored.status_code == 200
    assert restored.json()["status"] == "awaiting_approval"
    assert approval.status_code == 200
    assert final.json()["report"]["stage"] == "final"
    assert any(event["event"] == "approved" for event in final.json()["audit"])
    final_report_path = tmp_path / "investigations" / inv_id / "final_report.md"
    assert "₹1.00" in final_report_path.read_text(encoding="utf-8")


@pytest.mark.parametrize("body", [{}, {"config": "C2"}, {"snapshot": ""}])
def test_snapshot_investigation_rejects_missing_snapshot(monkeypatch, tmp_path, body):
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'api.db').as_posix()}")
    monkeypatch.setattr(backend_app, "STORE", store)

    with TestClient(backend_app.app) as client:
        response = client.post("/investigations/snapshot", json=body)

    assert response.status_code == 422


def test_snapshot_investigation_rejects_unknown_config(monkeypatch, tmp_path, snapshot_dir):
    snapshot = sorted(snapshot_dir.glob("*/sc-*"))[0]
    store = InvestigationStore(f"sqlite:///{(tmp_path / 'api.db').as_posix()}")
    monkeypatch.setattr(backend_app, "STORE", store)

    with TestClient(backend_app.app) as client:
        response = client.post(
            "/investigations/snapshot",
            json={"snapshot": str(snapshot), "config": "Z9"},
        )

    assert response.status_code == 422
    assert "unknown config" in response.json()["detail"]
