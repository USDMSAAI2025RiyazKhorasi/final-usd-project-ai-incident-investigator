"""Backend API: alert intake, investigations, approval workflow, reports.

    uvicorn backend.app:app --port 8080

Endpoints
  POST /alerts                         Alertmanager webhook; one investigation per firing alert
  POST /investigations/snapshot        {"snapshot": "snapshots/test/sc-061", "config": "C2"} demo without Docker
  GET  /investigations                 list
  GET  /investigations/{id}            report, evidence, ledger, trace, proposal
  POST /investigations/{id}/approve    header X-User; body {"hash": "<shown proposal hash>"}
  POST /investigations/{id}/reject     header X-User; body {"reason": "..."}

Identity is a demo header (X-User) mapped to roles in agent/users.yaml; put real auth in
front of this before using it anywhere shared.
"""
from __future__ import annotations

import json
import logging
import os
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import yaml
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from agent.common import Result
from agent.gate import load_policy
from agent.investigate import investigate
from agent.llm import load_dotenv
from agent.remediation.approval import ApprovalError, ApprovalService, proposal_hash
from agent.remediation.environment import DockerEnvironment, SimulatedEnvironment
from agent.report import render_markdown
from agent.state import ActionProposal, Evidence, Hypothesis, LedgerEntry, Report
from backend.store import InvestigationStore
from eval.config import load as load_config
from tools.backend import LiveBackend, SnapshotBackend

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]


def _configured_path(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    if not value:
        return default
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


LIVE_DIR = _configured_path("AII_LIVE_RESULTS_DIR", ROOT / "results" / "live")
OUT = _configured_path("AII_LIVE_INVESTIGATION_DIR", LIVE_DIR / "investigations")
CONFIGS = {path.stem for path in (ROOT / "eval" / "configs").glob("*.yaml")}
USERS = yaml.safe_load((ROOT / "agent" / "users.yaml").read_text())
_lock = threading.Lock()
INV: dict[str, dict] = {}            # id -> {status, key, result, approvals, env, snapshot}
STORE = InvestigationStore.from_env()
log = logging.getLogger(__name__)


class SnapshotRequest(BaseModel):
    snapshot: str = Field(min_length=1)
    config: str = "C2"


def _view(i: dict) -> dict:
    result = i.get("result")
    if result is None:
        return {k: i.get(k) for k in (
            "id", "status", "key", "config", "snapshot", "created", "error", "duplicates",
            "report", "markdown", "evidence", "ledger", "trace", "usage", "proposal",
            "proposal_hash", "audit", "outcome",
        )}
    report = result.report
    service = i.get("approvals")
    proposal = service.proposals.get(report.proposed_action.id) if service and report.proposed_action else None
    return {
        **{k: i.get(k) for k in ("id", "status", "key", "config", "snapshot", "created", "error", "duplicates")},
        "report": json.loads(report.model_dump_json()),
        "markdown": render_markdown(result, i.get("outcome")),
        "evidence": [e.model_dump(mode="json") for e in result.evidence],
        "hypotheses": [h.model_dump(mode="json") for h in result.hypotheses],
        "ledger": [entry.model_dump(mode="json") for entry in result.ledger],
        "trace": result.trace,
        "usage": result.usage,
        "proposal": json.loads(proposal.model_dump_json()) if proposal else None,
        "proposal_hash": proposal_hash(proposal) if proposal else None,
        "audit": service.log if service else [],
        "outcome": i.get("outcome"),
    }


def _investigation_summary(record: dict) -> dict:
    report = record.get("report")
    report = report if isinstance(report, dict) else {}
    root_cause = report.get("root_cause")
    root_cause = root_cause if isinstance(root_cause, dict) else {}
    proposal = record.get("proposal") or report.get("proposed_action") or {}
    proposal = proposal if isinstance(proposal, dict) else {}
    outcome = record.get("outcome") or report.get("outcome") or {}
    outcome = outcome if isinstance(outcome, dict) else {}
    usage = record.get("usage")
    usage = usage if isinstance(usage, dict) else {}
    return {
        "id": record.get("id"),
        "status": record.get("status", "unknown"),
        "key": record.get("key"),
        "created": record.get("created"),
        "config": record.get("config"),
        "snapshot": record.get("snapshot"),
        "error": record.get("error"),
        "summary": report.get("summary"),
        "cause_service": root_cause.get("service"),
        "cause_type": root_cause.get("cause_type"),
        "gate_result": report.get("gate_result"),
        "action": proposal.get("action"),
        "action_target": proposal.get("target"),
        "action_status": outcome.get("status") or proposal.get("status"),
        "llm_calls": usage.get("llm_calls"),
        "tool_calls": usage.get("tool_calls"),
        "tokens": usage.get("tokens"),
        "latency_s": usage.get("latency_s"),
        "cost_inr": usage.get("cost_inr"),
        "cost_usd": usage.get("cost_usd"),
        "cost_currency": usage.get("cost_currency"),
    }


def _persist(i: dict) -> None:
    payload = _view(i)
    result = i.get("result")
    payload["recovery"] = {
        "alert": i.get("alert"),
        "hypotheses": [h.model_dump(mode="json") for h in result.hypotheses] if result else [],
    }
    STORE.save(str(i["id"]), payload)


def _restore_pending_approval(record: dict) -> dict:
    proposal_data = record.get("proposal")
    if not proposal_data:
        raise ValueError("the persisted investigation has no action proposal")
    proposal = ActionProposal.model_validate(proposal_data)
    report = Report.model_validate(record["report"])
    result = Result(
        report=report,
        evidence=[Evidence.model_validate(item) for item in record.get("evidence", [])],
        hypotheses=[Hypothesis.model_validate(item) for item in record.get("recovery", {}).get("hypotheses", [])],
        ledger=[LedgerEntry.model_validate(item) for item in record.get("ledger", [])],
        trace=record.get("trace", []),
        usage=record.get("usage", {}),
        error=record.get("error"),
    )
    service = ApprovalService(load_policy(), USERS, audit_path=OUT / record["id"] / "audit.jsonl")
    service.restore_pending(proposal, audit=record.get("audit", []))
    snapshot = record.get("snapshot")
    if snapshot:
        snapshot_path = Path(snapshot)
        if not snapshot_path.is_absolute():
            snapshot_path = ROOT / snapshot_path
        if not snapshot_path.is_dir():
            raise ValueError(f"snapshot is unavailable: {snapshot_path}")
        env_factory = lambda: SimulatedEnvironment(snapshot_path)
    else:
        alert = record.get("recovery", {}).get("alert")
        labels = alert.get("labels", {}) if isinstance(alert, dict) else {}
        if not labels.get("alertname") or not labels.get("service") or not alert.get("startsAt"):
            raise ValueError("the persisted live alert is incomplete")
        env_factory = lambda: DockerEnvironment(
            alertname=labels["alertname"],
            alert_service=labels["service"],
            alert_started_at=alert["startsAt"],
        )
    return {
        "id": record["id"],
        "status": "awaiting_approval",
        "key": record.get("key"),
        "config": record.get("config"),
        "snapshot": snapshot,
        "created": record.get("created"),
        "alert": record.get("recovery", {}).get("alert"),
        "result": result,
        "approvals": service,
        "env_factory": env_factory,
    }


def recover_interrupted_investigations() -> None:
    for record in STORE.list():
        if record.get("status") == "awaiting_approval":
            try:
                restored = _restore_pending_approval(record)
            except (ApprovalError, KeyError, TypeError, ValueError) as error:
                record["status"] = "interrupted"
                record["error"] = f"The API restarted and could not restore approval: {error}"
                STORE.save(record["id"], record)
            else:
                INV[restored["id"]] = restored
        elif record.get("status") in ("investigating", "executing"):
            record["status"] = "interrupted"
            record["error"] = "The API restarted before this workflow completed. Start a new investigation."
            STORE.save(record["id"], record)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.investigation_store = STORE
    recover_interrupted_investigations()
    yield


app = FastAPI(title="AI Incident Investigator", lifespan=lifespan)


def _start(inv_id: str, backend, env_factory, config: str, key: str, snapshot: str | None = None,
           alert: dict | None = None) -> None:
    cfg = load_config(ROOT / "eval" / "configs" / f"{config}.yaml")
    with _lock:
        INV[inv_id] = {"id": inv_id, "status": "investigating", "key": key, "config": config, "snapshot": snapshot,
                       "created": datetime.now(timezone.utc).isoformat(),
                       "alert": alert or backend.alert()["alerts"][0]}
    _persist(INV[inv_id])

    def work():
        try:
            res = investigate(backend, cfg, OUT / inv_id, investigation_id=inv_id)
            svc = ApprovalService(load_policy(), USERS, audit_path=OUT / inv_id / "audit.jsonl")
            p = res.report.proposed_action
            if p is not None:
                env = env_factory()
                st = env.state(p.target.value) or {}
                p = svc.submit(p.model_copy(update={"preconditions": {**p.preconditions,
                                                                     "deploy_id": st.get("deploy_id"),
                                                                     "replicas": st.get("replicas")}}))
                res.report = res.report.model_copy(update={"proposed_action": p})
            with _lock:
                INV[inv_id].update(status="awaiting_approval" if p else "needs_review", result=res, approvals=svc,
                                   env_factory=env_factory)
            _persist(INV[inv_id])
        except Exception as e:
            log.exception("Investigation %s failed", inv_id)
            with _lock:
                INV[inv_id].update(status="failed", error=str(e))
            try:
                _persist(INV[inv_id])
            except Exception:
                log.exception("Could not persist failed investigation %s", inv_id)
    threading.Thread(target=work, daemon=True).start()


@app.get("/health")
def health():
    STORE.initialize()
    return {"ok": True, "investigations": len(STORE.list()), "storage": STORE.backend}


@app.post("/alerts")
def alerts(payload: dict):
    started = []
    for a in payload.get("alerts", []):
        if a.get("status") != "firing":
            continue
        key = f"{a['labels'].get('alertname')}|{a['labels'].get('service')}"
        with _lock:
            open_ = next((i for i in INV.values() if i["key"] == key and i["status"] not in ("closed", "failed")), None)
        if open_:
            open_.setdefault("duplicates", 0)
            open_["duplicates"] += 1
            _persist(open_)
            continue
        inv_id = f"inv-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
        backend = LiveBackend({"alerts": [a]}, deploy_log=LIVE_DIR / "deploys.jsonl",
                              commits_dir=LIVE_DIR / "commits")
        _start(inv_id, backend, lambda a=a: DockerEnvironment(alertname=a["labels"].get("alertname"),
                                                              alert_service=a["labels"].get("service"),
                                                              alert_started_at=a.get("startsAt")), "C2", key, alert=a)
        started.append(inv_id)
    return {"started": started}


@app.post("/investigations/snapshot")
def from_snapshot(body: SnapshotRequest):
    snap = Path(body.snapshot)
    snap = snap if snap.is_absolute() else ROOT / snap
    if not (snap / "alert.json").exists():
        raise HTTPException(404, f"no snapshot at {snap}")
    if body.config not in CONFIGS:
        raise HTTPException(422, f"unknown config {body.config}")
    inv_id = f"inv-{snap.name}-{uuid.uuid4().hex[:4]}"
    _start(inv_id, SnapshotBackend(snap), lambda: SimulatedEnvironment(snap), body.config,
           f"snapshot|{snap.name}|{inv_id}", str(snap))
    return {"id": inv_id}


@app.get("/investigations")
def list_investigations():
    records = {record["id"]: record for record in STORE.list()}
    records.update({inv_id: _view(item) for inv_id, item in INV.items()})
    return [
        _investigation_summary(record)
        for record in sorted(records.values(), key=lambda item: item.get("created", ""), reverse=True)
    ]


@app.get("/investigations/{inv_id}")
def get_investigation(inv_id: str):
    if inv_id in INV:
        return _view(INV[inv_id])
    record = STORE.get(inv_id)
    if record is None:
        raise HTTPException(404)
    return {key: value for key, value in record.items() if key != "recovery"}


@app.post("/investigations/{inv_id}/approve")
def approve(inv_id: str, body: dict, background: BackgroundTasks, x_user: str = Header(...)):
    i = INV.get(inv_id)
    if not i or i.get("status") != "awaiting_approval":
        raise HTTPException(409, "nothing awaiting approval")
    svc, pid = i["approvals"], i["result"].report.proposed_action.id
    now = datetime.now(timezone.utc)
    try:
        svc.approve(pid, x_user, now, seen_hash=body.get("hash"))
    except ApprovalError as e:
        raise HTTPException(403, str(e))
    i["status"] = "executing"
    _persist(i)

    def run():
        try:
            p = svc.execute(pid, i["env_factory"](), datetime.now(timezone.utc))
            outcome = {"action": f"{p.action} {p.target.value} {p.params}", "approved_by": p.approved_by,
                       "status": p.status, "verification": p.verification, "blocked_reason": p.blocked_reason}
            res = i["result"]
            res.report = res.report.model_copy(update={"stage": "final", "proposed_action": p, "outcome": outcome})
            (OUT / inv_id / "final_report.json").write_text(res.report.model_dump_json(indent=2), encoding="utf-8")
            (OUT / inv_id / "final_report.md").write_text(
                render_markdown(res, outcome), encoding="utf-8"
            )
            i.update(status="closed" if p.status == "resolved" else p.status, outcome=outcome)
        except Exception as error:
            i.update(status="failed", error=str(error))
            log.exception("Approval execution failed for investigation %s", inv_id)
        finally:
            _persist(i)
    background.add_task(run)
    return {"approved": pid, "by": x_user}


@app.post("/investigations/{inv_id}/reject")
def reject(inv_id: str, body: dict, x_user: str = Header(...)):
    i = INV.get(inv_id)
    if not i or i.get("status") != "awaiting_approval":
        raise HTTPException(409, "nothing awaiting approval")
    try:
        i["approvals"].reject(i["result"].report.proposed_action.id, x_user, datetime.now(timezone.utc),
                              body.get("reason", ""))
    except ApprovalError as e:
        raise HTTPException(403, str(e))
    i["status"] = "closed"
    _persist(i)
    return {"rejected": True}
