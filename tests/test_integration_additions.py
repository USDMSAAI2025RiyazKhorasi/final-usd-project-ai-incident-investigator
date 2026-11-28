"""Checks for the pieces added when the teammate's branch was merged into the main project."""
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import agent.graph_multi as graph_multi
import backend.app as backend_app
from agent.investigate import investigate
from agent.llm import BudgetExceeded
from agent.remediation.approval import ApprovalService, proposal_hash
from agent.remediation.environment import SimulatedEnvironment
from agent.remediation.rules import propose_action
from agent.report import render_markdown
from agent.state import Evidence, Hypothesis, Provenance
from backend.store import InvestigationStore
from eval.config import load_all
from eval.score import evidence_signature_hits
from tools.backend import SnapshotBackend

CONFIGS = load_all()
USERS = {"alice": "approver", "bob": "responder", "carol": "viewer"}


@pytest.fixture(scope="module")
def snaps(snapshot_dir):
    return sorted(snapshot_dir.glob("*/sc-*"))


def _ev(tool, args, summary):
    now = datetime.now(timezone.utc)
    return Evidence(id="e1", agent="metrics", hypothesis_id="h1", claimed="supports", summary=summary,
                    provenance=Provenance(tool=tool, args=args, called_at=now, data_start=now, data_end=now,
                                          raw_ref="x", raw_hash="y", mode="snapshot"))


# ------------------------------------------------------------------ graph
def test_budget_hit_in_final_decision_gives_a_capped_report(snaps, tmp_path, monkeypatch):
    real = graph_multi._decide

    def decide(inv, role, rnd, max_rounds, temperature=0.0, sample=0):
        if sample:                                   # the self-consistency samples in the final step
            raise BudgetExceeded("token budget exceeded")
        return real(inv, role, rnd, max_rounds, temperature=temperature, sample=sample)

    monkeypatch.setattr(graph_multi, "_decide", decide)
    res = investigate(SnapshotBackend(snaps[0]), CONFIGS["C2"], tmp_path / "inv")
    assert res.report.gate_result == "capped"
    assert res.error and "budget" in res.error


def test_usage_records_every_model_call(snaps, tmp_path):
    res = investigate(SnapshotBackend(snaps[0]), CONFIGS["C2"], tmp_path / "inv")
    calls = res.usage["calls"]
    assert len(calls) == res.usage["llm_calls"] > 0
    assert {"role", "tokens_in", "tokens_out", "latency_s", "cost_usd"} <= set(calls[0])


# ------------------------------------------------------------------ scoring
def test_metric_signature_matches_agent_facing_metric_name():
    ev = _ev("query_metrics", {"service": "orders", "metric": "memory"}, "orders memory normal 200, now 510")
    assert evidence_signature_hits([ev], ["metric:container_memory_bytes"], "orders")
    assert not evidence_signature_hits([ev], ["metric:container_memory_bytes"], "payments")
    assert not evidence_signature_hits([ev], ["metric:db_query_seconds"], "orders")


def test_metric_signature_ignores_non_metric_tools():
    ev = _ev("search_logs", {"service": "orders"}, "orders logged memory warnings")
    assert not evidence_signature_hits([ev], ["metric:container_memory_bytes"], "orders")


def test_score_rows_carry_component_metrics(snaps, tmp_path):
    import json

    from eval.run import run
    split = next(s.parent.name for s in snaps if s.parent.name != "test")
    run_dir = run("eval/configs/C2.yaml", split, snaps[0].parent.parent, tmp_path, runs=1, limit=1)
    row = json.loads((run_dir / "scores.jsonl").read_text().splitlines()[0])
    assert {"hypothesis_recall", "first_pick_correct", "critic_corrected", "evidence_by_agent"} <= set(row)
    assert set(row["evidence_by_agent"]) <= {"logs", "metrics", "changes"}


# ------------------------------------------------------------------ approvals
def _proposal(snap):
    root = Hypothesis(id="h1", service="payments", cause_type="resource_exhaustion", description="x")
    env = SimulatedEnvironment(snap)
    st = env.state("payments") or {}
    p = propose_action(root, ["e1"], {"deploy_id": st.get("deploy_id"), "replicas": st.get("replicas"),
                                      "alert_firing": True}, datetime.now(timezone.utc), 900,
                       {"restart", "rollback", "scale"})
    return p, env


def test_approval_state_survives_a_restart(snaps, tmp_path):
    from agent.gate import load_policy
    policy = load_policy()
    p, env = _proposal(snaps[0])
    assert p is not None
    svc = ApprovalService(policy, USERS)
    p = svc.submit(p)
    restored = ApprovalService.from_state(policy, USERS, svc.to_state())
    assert proposal_hash(restored.proposals[p.id]) == proposal_hash(p)
    now = datetime.now(timezone.utc)
    restored.approve(p.id, "alice", now, seen_hash=proposal_hash(p))
    done = restored.execute(p.id, env, now)
    assert done.status in ("resolved", "not_effective")
    again = ApprovalService.from_state(policy, USERS, restored.to_state())
    assert p.idempotency_key in again.executed_keys
    assert again.execute(p.id, env, now).status == "blocked"      # cannot run a second time


def test_expiry_still_applies_after_a_restart(snaps):
    from agent.gate import load_policy
    from agent.remediation.approval import ApprovalError
    policy = load_policy()
    p, _ = _proposal(snaps[0])
    svc = ApprovalService(policy, USERS)
    p = svc.submit(p)
    restored = ApprovalService.from_state(policy, USERS, svc.to_state())
    with pytest.raises(ApprovalError, match="expired"):
        restored.approve(p.id, "alice", p.expires_at + timedelta(seconds=1))


def _wait(client, inv_id, statuses, seconds=60):
    end = time.time() + seconds
    while time.time() < end:
        d = client.get(f"/investigations/{inv_id}").json()
        if d["status"] in statuses:
            return d
        time.sleep(0.1)
    raise AssertionError(f"{inv_id} stuck in {d['status']}")


def test_pending_approval_resumes_after_api_restart(snaps, tmp_path, monkeypatch):
    monkeypatch.setattr(backend_app, "STORE", InvestigationStore(f"sqlite:///{(tmp_path / 'api.db').as_posix()}"))
    monkeypatch.setattr(backend_app, "OUT", tmp_path / "out")
    monkeypatch.setattr(backend_app, "INV", {})
    snap = None
    with TestClient(backend_app.app) as client:
        for s in snaps:
            inv_id = client.post("/investigations/snapshot", json={"snapshot": str(s), "config": "C2"}).json()["id"]
            d = _wait(client, inv_id, ("awaiting_approval", "needs_review", "failed"))
            if d["status"] == "awaiting_approval":
                snap = s
                break
        assert snap is not None, "no snapshot produced an action to approve"
        shown_hash = d["proposal_hash"]

    backend_app.INV.clear()                         # the API process restarts
    with TestClient(backend_app.app) as client:
        d = client.get(f"/investigations/{inv_id}").json()
        assert d["status"] == "awaiting_approval"
        assert "_resume" not in d
        assert client.post(f"/investigations/{inv_id}/approve", json={"hash": shown_hash},
                           headers={"X-User": "bob"}).status_code == 403
        r = client.post(f"/investigations/{inv_id}/approve", json={"hash": shown_hash}, headers={"X-User": "alice"})
        assert r.status_code == 200
        d = _wait(client, inv_id, ("closed", "not_effective", "blocked", "failed"))
        assert d["status"] != "failed", d.get("error")
        assert "Did the preliminary diagnosis hold?" in d["markdown"]
        assert "Approved by alice" in d["markdown"]
        assert any(a["event"] == "approved" for a in d["audit"])
    assert (tmp_path / "out" / inv_id / "final_report.md").exists()


def test_rejection_writes_a_final_report(snaps, tmp_path, monkeypatch):
    monkeypatch.setattr(backend_app, "STORE", InvestigationStore(f"sqlite:///{(tmp_path / 'api.db').as_posix()}"))
    monkeypatch.setattr(backend_app, "OUT", tmp_path / "out")
    monkeypatch.setattr(backend_app, "INV", {})
    with TestClient(backend_app.app) as client:
        for s in snaps:
            inv_id = client.post("/investigations/snapshot", json={"snapshot": str(s), "config": "C2"}).json()["id"]
            d = _wait(client, inv_id, ("awaiting_approval", "needs_review", "failed"))
            if d["status"] == "awaiting_approval":
                break
        assert d["status"] == "awaiting_approval"
        r = client.post(f"/investigations/{inv_id}/reject", json={"reason": "not now"}, headers={"X-User": "alice"})
        assert r.status_code == 200
        d = client.get(f"/investigations/{inv_id}").json()
        assert d["status"] == "closed" and "Rejected by alice" in d["markdown"]


def test_relative_sqlite_path_is_inside_the_repository():
    store = InvestigationStore("sqlite:///results/live/x.db")
    assert store._sqlite_path.is_absolute()
    assert store._sqlite_path.parts[-3:] == ("results", "live", "x.db")


# ------------------------------------------------------------------ reports
def test_gated_report_says_what_a_reviewer_should_check(snaps, tmp_path):
    import copy
    from agent.gate import load_policy
    policy = copy.deepcopy(load_policy())
    policy["gate"]["threshold"] = 1.01             # nothing can pass
    res = investigate(SnapshotBackend(snaps[0]), CONFIGS["C2"], tmp_path / "inv", policy=policy)
    md = render_markdown(res)
    assert res.report.gate_result == "needs_review"
    assert "What a reviewer should check" in md and "usable for" in md
