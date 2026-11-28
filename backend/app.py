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
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import yaml
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException

from agent.gate import load_policy
from agent.investigate import investigate
from agent.common import Result
from agent.llm import load_dotenv
from agent.remediation.approval import ApprovalError, ApprovalService, proposal_hash
from agent.remediation.environment import DockerEnvironment, SimulatedEnvironment
from agent.report import render_markdown
from agent.state import Evidence, Hypothesis, LedgerEntry, Report
from backend.store import InvestigationStore
from eval.config import load as load_config
from tools.backend import LiveBackend, SnapshotBackend

load_dotenv()
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "live" / "investigations"
USERS = yaml.safe_load((ROOT / "agent" / "users.yaml").read_text())
_lock = threading.Lock()
INV: dict[str, dict] = {}            # id -> {status, key, result, approvals, env, snapshot}
STORE = InvestigationStore.from_env()
log = logging.getLogger(__name__)


PUBLIC = ("id", "status", "key", "config", "snapshot", "created", "error", "duplicates")
IN_FLIGHT = ("investigating", "executing")


def _env_factory(desc: dict):
    """Rebuild the environment an action runs against from its stored description."""
    if desc["kind"] == "snapshot":
        return lambda: SimulatedEnvironment(Path(desc["path"]))
    return lambda: DockerEnvironment(alertname=desc.get("alertname"), alert_service=desc.get("service"))


def _view(i: dict) -> dict:
    result = i.get("result")
    if result is None:
        return {k: i.get(k) for k in (*PUBLIC, "report", "markdown", "evidence", "ledger", "trace", "usage",
                                      "proposal", "proposal_hash", "audit", "outcome")}
    report = result.report
    service = i.get("approvals")
    proposal = service.proposals.get(report.proposed_action.id) if service and report.proposed_action else None
    return {
        **{k: i.get(k) for k in PUBLIC},
        "report": json.loads(report.model_dump_json()),
        "markdown": render_markdown(result, i.get("outcome"), service.log if service else None),
        "evidence": [e.model_dump(mode="json") for e in result.evidence],
        "ledger": [entry.model_dump(mode="json") for entry in result.ledger],
        "trace": result.trace,
        "usage": result.usage,
        "proposal": json.loads(proposal.model_dump_json()) if proposal else None,
        "proposal_hash": proposal_hash(proposal) if proposal else None,
        "audit": service.log if service else [],
        "outcome": i.get("outcome"),
    }


def _persist(i: dict) -> None:
    """Store the public view plus what a restarted API needs to resume a pending approval."""
    record = _view(i)
    if i.get("result") is not None and i.get("approvals") is not None and i.get("env"):
        record["_resume"] = {"approvals": i["approvals"].to_state(), "env": i["env"],
                             "hypotheses": [h.model_dump(mode="json") for h in i["result"].hypotheses]}
    STORE.save(str(i["id"]), record)


def _public(record: dict) -> dict:
    return {k: v for k, v in record.items() if not k.startswith("_")}


def _rehydrate(record: dict) -> dict:
    """Turn a stored record back into a live investigation that can still be approved or rejected."""
    resume = record["_resume"]
    result = Result(report=Report.model_validate(record["report"]),
                    evidence=[Evidence.model_validate(e) for e in record.get("evidence") or []],
                    hypotheses=[Hypothesis.model_validate(h) for h in resume.get("hypotheses") or []],
                    ledger=[LedgerEntry.model_validate(entry) for entry in record.get("ledger") or []],
                    trace=record.get("trace") or [], usage=record.get("usage") or {}, error=record.get("error"))
    approvals = ApprovalService.from_state(load_policy(), USERS, resume["approvals"],
                                           audit_path=OUT / record["id"] / "audit.jsonl")
    return {**{k: record.get(k) for k in PUBLIC}, "result": result, "approvals": approvals,
            "env": resume["env"], "env_factory": _env_factory(resume["env"]), "outcome": record.get("outcome")}


def recover_investigations() -> None:
    """After a restart: pending approvals resume (expiry and re-validation still apply);
    work that was mid-flight is marked interrupted and never resumed automatically."""
    for record in STORE.list():
        status = record.get("status")
        if status == "awaiting_approval" and record.get("_resume") and record.get("report"):
            with _lock:
                INV[record["id"]] = _rehydrate(record)
        elif status in IN_FLIGHT or status == "awaiting_approval":
            record["status"] = "interrupted"
            record["error"] = ("The API restarted before this workflow completed. "
                               + ("Check the target's state before acting: an approved action may have started. "
                                  if status == "executing" else "") + "Start a new investigation.")
            STORE.save(record["id"], record)


# kept for callers of the earlier name
recover_interrupted_investigations = recover_investigations


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.investigation_store = STORE
    recover_investigations()
    yield


app = FastAPI(title="AI Incident Investigator", lifespan=lifespan)


def _start(inv_id: str, backend, env: dict, config: str, key: str, snapshot: str | None = None) -> None:
    cfg = load_config(ROOT / "eval" / "configs" / f"{config}.yaml")
    env_factory = _env_factory(env)
    with _lock:
        INV[inv_id] = {"id": inv_id, "status": "investigating", "key": key, "config": config, "snapshot": snapshot,
                       "created": datetime.now(timezone.utc).isoformat()}
    _persist(INV[inv_id])

    def work():
        try:
            res = investigate(backend, cfg, OUT / inv_id, investigation_id=inv_id)
            svc = ApprovalService(load_policy(), USERS, audit_path=OUT / inv_id / "audit.jsonl")
            p = res.report.proposed_action
            if p is not None:
                st = env_factory().state(p.target.value) or {}
                p = svc.submit(p.model_copy(update={"preconditions": {**p.preconditions,
                                                                     "deploy_id": st.get("deploy_id"),
                                                                     "replicas": st.get("replicas")}}))
                res.report = res.report.model_copy(update={"proposed_action": p})
            with _lock:
                INV[inv_id].update(status="awaiting_approval" if p else "needs_review", result=res, approvals=svc,
                                   env=env, env_factory=env_factory)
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


def _write_final(inv_id: str, i: dict, outcome: dict) -> None:
    res = i["result"]
    p = i["approvals"].proposals.get(res.report.proposed_action.id) if res.report.proposed_action else None
    res.report = res.report.model_copy(update={"stage": "final", "proposed_action": p, "outcome": outcome})
    (OUT / inv_id).mkdir(parents=True, exist_ok=True)
    (OUT / inv_id / "final_report.json").write_text(res.report.model_dump_json(indent=2))
    (OUT / inv_id / "final_report.md").write_text(render_markdown(res, outcome, i["approvals"].log))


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
            open_ = next((i for i in INV.values() if i["key"] == key and i["status"] not in ("closed", "failed", "interrupted")), None)
        if open_:
            open_.setdefault("duplicates", 0)
            open_["duplicates"] += 1
            _persist(open_)
            continue
        inv_id = f"inv-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:4]}"
        backend = LiveBackend({"alerts": [a]}, deploy_log=ROOT / "results" / "live" / "deploys.jsonl",
                              commits_dir=ROOT / "results" / "live" / "commits")
        _start(inv_id, backend, {"kind": "docker", "alertname": a["labels"].get("alertname"),
                                 "service": a["labels"].get("service")}, "C2", key)
        started.append(inv_id)
    return {"started": started}


@app.post("/investigations/snapshot")
def from_snapshot(body: dict):
    snap = Path(body["snapshot"])
    snap = snap if snap.is_absolute() else ROOT / snap
    if not (snap / "alert.json").exists():
        raise HTTPException(404, f"no snapshot at {snap}")
    inv_id = f"inv-{snap.name}-{uuid.uuid4().hex[:4]}"
    _start(inv_id, SnapshotBackend(snap), {"kind": "snapshot", "path": str(snap)}, body.get("config", "C2"),
           f"snapshot|{snap.name}|{inv_id}", str(snap))
    return {"id": inv_id}


@app.get("/investigations")
def list_investigations():
    records = {record["id"]: _public(record) for record in STORE.list()}
    records.update({inv_id: _view(item) for inv_id, item in INV.items()})
    return [{k: record.get(k) for k in ("id", "status", "key", "created")}
            for record in sorted(records.values(), key=lambda item: item.get("created", ""), reverse=True)]


@app.get("/investigations/{inv_id}")
def get_investigation(inv_id: str):
    if inv_id in INV:
        return _view(INV[inv_id])
    record = STORE.get(inv_id)
    if record is None:
        raise HTTPException(404)
    return _public(record)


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
                       "approved_at": p.approved_at, "status": p.status, "verification": p.verification,
                       "blocked_reason": p.blocked_reason}
            _write_final(inv_id, i, outcome)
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
    outcome = {"status": "rejected", "rejected_by": x_user, "reason": body.get("reason", "")}
    _write_final(inv_id, i, outcome)
    i.update(status="closed", outcome=outcome)
    _persist(i)
    return {"rejected": True}
