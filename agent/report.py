"""Human-readable reports: preliminary (at diagnosis) and final (after remediation)."""
from __future__ import annotations


def _ev_lines(result, ids: set[str] | None = None) -> list[str]:
    out = []
    for e in result.evidence:
        if ids is not None and e.id not in ids:
            continue
        status = "usable" if e.usable else (e.structural_reason if e.structural != "valid"
                                            else f"verifier: {e.verdict}" if e.verdict not in ("SUPPORTS", "CONTRADICTS") or not e.usable
                                            else "rejected")
        out.append(f"- **{e.id}** ({e.agent}, {e.claimed} {e.hypothesis_id}, {status}): {e.summary} "
                   f"_[{e.provenance.tool} {e.call_id or ''}]_")
    return out


SPECIALIST_AGENTS = ("logs", "metrics", "changes")


def _missing_evidence(result) -> list[str]:
    """For a case sent to human review: which kinds of evidence the top hypotheses still lack."""
    out = []
    agents_seen = {e.agent for e in result.evidence}
    for h in result.report.top_hypotheses:
        usable = [e for e in result.evidence if e.hypothesis_id == h.id and e.usable]
        have = {e.agent for e in usable}
        if agents_seen & set(SPECIALIST_AGENTS):
            lacking = [a for a in SPECIALIST_AGENTS if a not in have]
            what = ", ".join(f"{a} evidence" for a in lacking) if lacking else "nothing; the evidence is balanced"
        else:
            what = "supporting evidence" if not any(e.claimed == "supports" for e in usable) else \
                "independent confirmation"
        sup = sum(e.claimed == "supports" for e in usable)
        con = sum(e.claimed == "contradicts" for e in usable)
        out.append(f"- {h.id} ({h.cause_type.value} in {h.service.value}): {sup} usable for, {con} against; "
                   f"missing {what}")
    return out


def _final_lines(result, outcome: dict, audit: list[dict] | None) -> list[str]:
    status = outcome.get("status")
    lines = ["## Approval and execution"]
    if status == "rejected":
        lines.append(f"- Rejected by {outcome.get('rejected_by')}: {outcome.get('reason') or 'no reason given'}")
    elif outcome.get("action") in (None, "none"):
        lines.append(f"- No action ran ({outcome.get('reason', 'no action proposed')}).")
    else:
        lines.append(f"- Action: {outcome.get('action')}")
        if outcome.get("approved_by"):
            at = outcome.get("approved_at")
            lines.append(f"- Approved by {outcome['approved_by']}" + (f" at {str(at)[:19]} UTC" if at else ""))
        lines.append(f"- Result: {status}" + (f" ({outcome['blocked_reason']})" if outcome.get("blocked_reason") else ""))
    v = outcome.get("verification") or {}
    if v:
        lines += ["", "## Verification"] + [f"- {k}: {val}" for k, val in v.items()]
    held = outcome.get("preliminary_diagnosis_held")
    if held is None:
        held = {"resolved": "yes: the fix for this diagnosis resolved the incident",
                "not_effective": "no: the fix did not resolve the incident, so the case is reopened",
                "blocked": "not tested: execution was blocked and the case is reopened",
                "rejected": "not tested: the action was rejected"}.get(status, "not tested")
    elif held is True:
        held = "yes"
    elif held is False:
        held = "no"
    lines += ["", "## Did the preliminary diagnosis hold?", str(held)]
    events = [(str(a.get("at", ""))[:19], a.get("event"), a.get("by") or a.get("reason") or "") for a in audit or []]
    events += [(f"+{t['t']}s", f"{t['kind']} {t.get('what', '')}".strip(), t.get("agent", ""))
               for t in result.report.timeline if t.get("kind") == "decision"]
    if events:
        lines += ["", "## Timeline"] + [f"- {when} {what}" + (f" ({who})" if who else "") for when, what, who in events]
    return lines + [""]


def render_markdown(result, outcome: dict | None = None, audit: list[dict] | None = None) -> str:
    r = result.report
    stage = "Final incident report" if outcome else "Preliminary investigation report"
    lines = [f"# {stage}: {r.investigation_id}", ""]
    if r.root_cause:
        h = r.root_cause
        lines += [f"**Root cause:** {h.cause_type.value.replace('_', ' ')} in **{h.service.value}**. {h.description}"]
    else:
        lines += ["**Root cause:** not established."]
    c = r.confidence
    fmt = lambda x: "n/a" if x is None else f"{x:.2f}"
    lines += ["", f"**Gate:** {r.gate_result}  |  confidence: stated {fmt(c.verbal)}, agreement {fmt(c.self_consistency)}, "
                  f"evidence margin {fmt(c.evidence_margin)}, calibrated {fmt(c.combined)}", ""]
    if r.top_hypotheses:
        lines += ["## Hypotheses (ranked)"] + [f"{i + 1}. {h.cause_type.value} in {h.service.value} ({h.id}): {h.description}"
                                               for i, h in enumerate(r.top_hypotheses)] + [""]
    lines += ["## Evidence"] + (_ev_lines(result) or ["(none)"]) + [""]
    if result.ledger:
        lines += ["## Contradiction ledger"] + [
            f"- {l.evidence_id} against {l.hypothesis_id}: "
            + (f"answered by the critic: {l.resolved_by_critic}" if l.resolved_by_critic else "**open**")
            for l in result.ledger] + [""]
    elif r.open_contradictions:
        lines += ["## Open contradictions"] + [f"- {l.evidence_id} against {l.hypothesis_id}" for l in r.open_contradictions] + [""]
    a = r.proposed_action
    if a:
        lines += ["## Proposed action", f"{a.action} **{a.target.value}** {a.params or ''} - status {a.status}, "
                  f"expires {a.expires_at:%H:%M:%S} UTC, needs role `{a.required_role}`", ""]
    elif r.gate_result != "pass":
        why = ("the investigation hit its budget cap, so the result is uncertain" if r.gate_result == "capped"
               else "confidence is below the gate threshold")
        lines += ["## Proposed action", f"None: {why}. Needs human review.", ""]
        if r.top_hypotheses:
            lines += ["## What a reviewer should check"] + _missing_evidence(result) + [""]
    lines += ["## Summary", r.summary or "", ""]
    if outcome:
        lines += _final_lines(result, outcome, audit)
    u = result.usage
    lines += [f"_Cost: {u['tokens']} tokens, {u['llm_calls']} model calls, {u['tool_calls']} tool calls, "
              f"US${u['cost_usd']:.4f}, {u['latency_s']:.1f}s_"]
    return "\n".join(lines)
