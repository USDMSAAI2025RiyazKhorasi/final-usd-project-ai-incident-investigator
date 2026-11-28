"""Score reports against ground truth (Jira AII-10).

One row per investigation. Aggregates, significance tests and risk-coverage
curves live in eval/analysis (AII-40).

    python -m eval.score --run results/runs/<run_id>
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent.state import Evidence, Report
from scenarios.schema import Scenario


# The catalogue names metrics as Prometheus series; agents query them by these agent-facing names
# (tools/toolkit.py METRICS). A metric signature matches either spelling.
METRIC_ALIASES = {
    "container_memory_bytes": {"memory"},
    "process_cpu_seconds_total": {"cpu"},
    "http_request_duration_seconds": {"latency_p95"},
    "db_query_seconds": {"db_query_p95"},
    "disk_free_bytes": {"disk_free"},
    "db_pool_in_use": {"db_pool_in_use"},
    "dependency_up": {"dependency_up"},
    "http_requests_total": {"error_rate", "request_rate"},
}
METRIC_TOOLS = {"query_metrics", "scan_anomalies"}


def _metric_hit(ev: Evidence, needle: str, service: str | None) -> bool:
    if ev.provenance.tool not in METRIC_TOOLS:
        return False
    names = METRIC_ALIASES.get(needle, set()) | {needle}
    args = ev.provenance.args or {}
    words = set(ev.summary.lower().replace(",", " ").replace(":", " ").split())
    if not (args.get("metric") in names or names & words):
        return False
    if service is None:
        return True
    return args.get("service") == service or service in words


def evidence_signature_hits(cited: list[Evidence], expected: list[str], service: str | None = None) -> set[str]:
    """Which expected signatures ('log:timeout after', 'deploy:d-7f3', 'metric:db_query_seconds') the cited
    evidence covers. Metric signatures also match the agent-facing metric name, on the root-cause service."""
    hits = set()
    for sig in expected:
        kind, _, needle = sig.partition(":")
        for ev in cited:
            text = f"{ev.summary} {ev.provenance.args}"
            if needle.lower() in text.lower() or (kind == "metric" and _metric_hit(ev, needle, service)):
                hits.add(sig)
    return hits


def score(report: Report, scenario: Scenario, cited: list[Evidence], cost_usd: float,
          latency_s: float, tokens: int) -> dict:
    gt = scenario.ground_truth
    rc = report.root_cause
    service_ok = bool(rc and rc.service == gt.root_cause_service)
    type_ok = bool(rc and rc.cause_type == gt.root_cause_type)
    top3_ok = any(h.service == gt.root_cause_service and h.cause_type == gt.root_cause_type
                  for h in report.top_hypotheses[:3])
    svc = gt.root_cause_service.value
    hits = evidence_signature_hits(cited, gt.expected_evidence, svc)
    matched_items = [e for e in cited if evidence_signature_hits([e], gt.expected_evidence, svc)]
    fix = report.proposed_action
    return {
        "scenario": scenario.id,
        "family": scenario.family,
        "split": scenario.split,
        "fault": scenario.fault,
        "difficulty": scenario.difficulty,
        "held_out_fault": scenario.held_out_fault,
        "pred_service": rc.service.value if rc else None,
        "pred_type": rc.cause_type.value if rc else None,
        "true_service": gt.root_cause_service.value,
        "true_type": gt.root_cause_type.value,
        "service_correct": service_ok,
        "type_correct": type_ok,
        "joint_correct": service_ok and type_ok,          # primary metric
        "top3_correct": top3_ok,
        "gate_result": report.gate_result,
        "answered": report.gate_result == "pass",
        "conf_verbal": report.confidence.verbal,
        "conf_self_consistency": report.confidence.self_consistency,
        "conf_evidence_margin": report.confidence.evidence_margin,
        "conf_combined": report.confidence.combined,
        "evidence_precision": len(matched_items) / len(cited) if cited else None,
        "evidence_recall": len(hits) / len(gt.expected_evidence) if gt.expected_evidence else None,
        "fix_correct": bool(fix and fix.action == gt.correct_fix.action
                            and fix.target == gt.correct_fix.target),
        "cost_usd": cost_usd,
        "latency_s": latency_s,
        "tokens": tokens,
    }


def component_metrics(inv_dir: Path, report: Report, scenario: Scenario, evidence: list[Evidence]) -> dict:
    """Per-component checks from the architecture: supervisor hypothesis recall, whether the critic
    corrected a wrong first pick, and evidence quality per specialist."""
    gt = scenario.ground_truth
    truth = (gt.root_cause_service.value, gt.root_cause_type.value)
    hyps = json.loads((inv_dir / "hypotheses.json").read_text()) if (inv_dir / "hypotheses.json").exists() else []
    initial = [h for h in hyps if h.get("created_by") in ("supervisor", "single")]
    trace = [json.loads(line) for line in (inv_dir / "trace.jsonl").read_text().splitlines()] \
        if (inv_dir / "trace.jsonl").exists() else []
    by_id = {h["id"]: (h["service"], h["cause_type"]) for h in hyps}
    critic = [e for e in trace if e.get("kind") == "decision" and e.get("role") == "critic"]
    first = by_id.get(critic[0].get("hypothesis")) if critic else None
    final_ok = bool(report.root_cause and (report.root_cause.service.value, report.root_cause.cause_type.value) == truth)
    svc = gt.root_cause_service.value
    per_agent: dict[str, dict] = {}
    for e in evidence:
        a = per_agent.setdefault(e.agent, {"items": 0, "usable": 0, "matched": 0, "rejected": {}})
        a["items"] += 1
        a["usable"] += e.usable
        a["matched"] += bool(evidence_signature_hits([e], gt.expected_evidence, svc))
        if not e.usable:
            why = (f"structural: {e.structural_reason}" if e.structural != "valid"
                   else f"verifier: {e.verdict}" if e.verdict not in ("SUPPORTS", "CONTRADICTS")
                   else "after symptom" if e.precedes_symptom is False else "verdict disagrees with claim")
            a["rejected"][why] = a["rejected"].get(why, 0) + 1
    return {
        "hypothesis_recall": any((h["service"], h["cause_type"]) == truth for h in initial) if initial else None,
        "initial_hypotheses": len(initial),
        "critic_rounds": len({e.get("round") for e in critic}),
        "first_pick_correct": (first == truth) if critic else None,
        "critic_corrected": (first != truth and final_ok) if critic else None,
        "evidence_by_agent": per_agent,
    }


def score_run(run_dir: Path, snapshots: Path) -> int:
    """Score every finished investigation under run_dir; write scores.jsonl. Returns the count."""
    import yaml
    split = json.loads((run_dir / "run.json").read_text())["split"]
    cfg_id = json.loads((run_dir / "run.json").read_text())["config"]["id"]
    rows = []
    for rep_path in sorted(run_dir.glob("sc-*/r*/report.json")):
        inv = rep_path.parent
        sid, run_no = inv.parent.name, int(inv.name[1:])
        scenario = Scenario(**yaml.safe_load((snapshots / split / sid / "scenario.yaml").read_text()))
        report = Report.model_validate_json(rep_path.read_text())
        evidence = [Evidence(**e) for e in json.loads((inv / "evidence.json").read_text())]
        usage = json.loads((inv / "usage.json").read_text())
        cited = [e for e in evidence if e.id in set(report.evidence_ids)]
        row = score(report, scenario, cited, usage["cost_usd"], usage["latency_s"], usage["tokens"])
        row.update(config=cfg_id, run=run_no, intensity=scenario.intensity, noise=scenario.noise,
                   llm_calls=usage["llm_calls"], tool_calls=usage["tool_calls"], error=usage.get("error"),
                   evidence_items=len(evidence),
                   evidence_rejected=sum(1 for e in evidence if not e.usable),
                   capped=report.gate_result == "capped",
                   **component_metrics(inv, report, scenario, evidence))
        rows.append(row)
    (run_dir / "scores.jsonl").write_text("".join(json.dumps(r, default=str) + "\n" for r in rows))
    return len(rows)


def main(run_dir: Path, snapshots: Path) -> None:
    n = score_run(run_dir, snapshots)
    print(f"scored {n} investigations -> {run_dir / 'scores.jsonl'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--snapshots", type=Path, default=Path("snapshots"))
    a = ap.parse_args()
    main(a.run, a.snapshots)
