"""LangGraph workflow for the multi-agent investigation and critic loop."""
from __future__ import annotations

from collections.abc import Callable

from langgraph.graph import END, START, StateGraph

from agent.common import (
    Investigation,
    Result,
    add_hypothesis,
    board,
    evidence_margin,
    finish,
    ledger_text,
    make_evidence,
    open_ledger,
    prompt,
    ranking_by_evidence,
    react,
    result_of,
    tools_for,
    validate,
)
from agent.graph_state import WorkflowState
from agent.llm import BudgetExceeded, parse_json
from agent.state import ConfidenceSignals
from tools.toolkit import ALL_TOOLS

SPECIALISTS = {
    "logs": {
        "speciality": "logs analyst",
        "steps": 5,
        "focus": "You read application logs: error and warning patterns, when they started, and which service they come from.",
        "tools": ["search_logs", "get_service_graph", "search_runbooks"],
    },
    "metrics": {
        "speciality": "metrics analyst",
        "steps": 5,
        "focus": "You read time-series metrics: which signals departed from normal, on which service, and in what order.",
        "tools": ["scan_anomalies", "query_metrics", "get_service_graph", "search_runbooks"],
    },
    "changes": {
        "speciality": "changes analyst",
        "steps": 4,
        "focus": "You read the release history and code diffs, and judge whether a release could explain the incident.",
        "tools": ["list_deploys", "get_commit_diff", "get_service_graph", "search_runbooks"],
    },
    "investigator": {
        "speciality": "investigator",
        "steps": 12,
        "focus": "You gather logs, metrics and release evidence yourself.",
        "tools": [tool for tool in ALL_TOOLS if tool != "get_alert"],
    },
}
DEFAULT_ASK = "Find evidence for and against each hypothesis, especially the first."


def _hyp_text(inv: Investigation) -> str:
    return "\n".join(
        f"{hypothesis.id}: {hypothesis.cause_type.value} in {hypothesis.service.value}. "
        f"{hypothesis.description}"
        for hypothesis in inv.hypotheses
    )


def _run_specialist(inv: Investigation, name: str, instruction: str, steps: int | None = None) -> None:
    specialist = SPECIALISTS[name]
    permitted = tools_for(inv.cfg, specialist["tools"])
    max_steps = steps or specialist["steps"]
    system = prompt(
        "specialist",
        speciality=specialist["speciality"],
        focus=specialist["focus"],
        hypotheses=_hyp_text(inv),
        instruction=instruction or DEFAULT_ASK,
        tools=inv.toolkit.specs(permitted),
        max_steps=max_steps,
    )
    final, _ = react(
        inv,
        f"specialist:{name}",
        name,
        system,
        "Begin.",
        permitted,
        max_steps,
        context={
            "speciality": name,
            "hypotheses": list(inv.hypotheses),
            "instruction": instruction,
            "inv": inv,
        },
    )
    new_hypothesis = final.get("new_hypothesis")
    if isinstance(new_hypothesis, dict) and len(inv.hypotheses) < 5:
        hypothesis = add_hypothesis(inv, new_hypothesis, name)
        if hypothesis:
            inv.trace.add(
                "hypothesis",
                id=hypothesis.id,
                by=name,
                service=hypothesis.service.value,
                cause=hypothesis.cause_type.value,
            )
    validate(inv, make_evidence(inv, final.get("evidence") or [], name))


def _decide(
    inv: Investigation,
    role: str,
    round_number: int,
    max_rounds: int,
    temperature: float = 0.0,
    sample: int = 0,
) -> dict:
    alert_data = inv.alert
    alert = (
        f"{alert_data['labels']['alertname']} on {alert_data['labels']['service']}: "
        f"{alert_data['annotations']['summary']}"
    )
    if role == "critic":
        system = prompt(
            "critic",
            alert=alert,
            board=board(inv),
            ledger=ledger_text(inv),
            round=round_number,
            max_rounds=max_rounds,
        )
    else:
        system = prompt("conclude", alert=alert, board=board(inv))
    text = inv.llm.complete(
        role,
        system,
        [{"role": "user", "content": "Decide now."}],
        temperature=temperature,
        max_tokens=900,
        context={
            "inv": inv,
            "round": round_number,
            "max_rounds": max_rounds,
            "temperature": temperature,
            "sample": sample,
        },
    )
    try:
        verdict = parse_json(text)
        verdict = verdict if isinstance(verdict, dict) else {}
    except ValueError:
        verdict = {}
    hypothesis_ids = {hypothesis.id for hypothesis in inv.hypotheses}
    if verdict.get("hypothesis_id") not in hypothesis_ids:
        verdict["hypothesis_id"] = (ranking_by_evidence(inv) or [None])[0]
    ranking = [item for item in verdict.get("ranking") or [] if item in hypothesis_ids]
    verdict["ranking"] = ranking + [
        item for item in ranking_by_evidence(inv) if item not in ranking
    ]
    if verdict["ranking"] and verdict["ranking"][0] != verdict["hypothesis_id"]:
        verdict["ranking"].remove(verdict["hypothesis_id"])
        verdict["ranking"].insert(0, verdict["hypothesis_id"])
    try:
        verdict["confidence"] = min(1.0, max(0.0, float(verdict.get("confidence"))))
    except (TypeError, ValueError):
        verdict["confidence"] = None
    if sample == 0:
        inv.trace.add(
            "decision",
            role=role,
            round=round_number,
            decision=verdict.get("decision", "accept"),
            hypothesis=verdict["hypothesis_id"],
            confidence=verdict["confidence"],
            reason=str(verdict.get("reason", ""))[:500],
        )
    return verdict


def _supervisor(state: WorkflowState) -> dict:
    inv = state["inv"]
    cfg = inv.cfg
    policy = inv.policy
    try:
        alert = inv.tool("get_alert", agent="supervisor")
        service_graph = inv.tool("get_service_graph", agent="supervisor")
        scan = inv.tool("scan_anomalies", agent="supervisor")
        text = inv.llm.complete(
            "supervisor",
            prompt("supervisor"),
            [
                {
                    "role": "user",
                    "content": (
                        f"Alert: {alert['summary']}\n\nService map:\n{service_graph['summary']}\n\n"
                        f"Anomaly scan:\n{scan['summary']}"
                    ),
                }
            ],
            max_tokens=900,
            context={
                "inv": inv,
                "calls": [alert["call_id"], service_graph["call_id"], scan["call_id"]],
            },
        )
        try:
            plan = parse_json(text)
            plan = plan if isinstance(plan, dict) else {}
        except ValueError:
            plan = {}
        for hypothesis in (plan.get("hypotheses") or [])[:4]:
            if isinstance(hypothesis, dict):
                add_hypothesis(inv, hypothesis, "supervisor")
        inv.trace.add(
            "plan",
            hypotheses=[hypothesis.model_dump(mode="json") for hypothesis in inv.hypotheses],
            assignments=plan.get("assignments"),
        )
        if not inv.hypotheses:
            report = finish(
                inv,
                None,
                [],
                ConfidenceSignals(),
                note="The supervisor produced no valid hypothesis.",
            )
            return {"report": report, "result": result_of(inv, report), "route": "end"}

        if cfg.architecture == "multi_merged":
            assignments = {"investigator": DEFAULT_ASK}
        else:
            given_assignments = plan.get("assignments") if isinstance(plan.get("assignments"), dict) else {}
            assignments = {
                name: str(instruction)
                for name, instruction in given_assignments.items()
                if name in ("logs", "metrics", "changes") and instruction
            }
            assignments = assignments or {
                name: DEFAULT_ASK for name in ("logs", "metrics", "changes")
            }
        max_rounds = policy["caps"]["critic_rounds"] if cfg.critic else 1
        return {
            "assignments": assignments,
            "current_round": 1,
            "max_rounds": max_rounds,
            "verdict": {},
            "route": "evidence",
        }
    except BudgetExceeded as error:
        return {"error": str(error), "route": "capped"}


def _evidence_round(state: WorkflowState) -> dict:
    inv = state["inv"]
    try:
        for name, instruction in state["assignments"].items():
            _run_specialist(
                inv,
                name,
                instruction,
                steps=None if state["current_round"] == 1 else 3,
            )
        if inv.cfg.critic:
            return {"route": "critic"}
        verdict = _decide(inv, "conclude", 1, 1)
        return {"verdict": verdict, "route": "finalize"}
    except BudgetExceeded as error:
        return {"error": str(error), "route": "capped"}


def _critic_round(state: WorkflowState) -> dict:
    inv = state["inv"]
    verdict = _decide(
        inv,
        "critic",
        state["current_round"],
        state["max_rounds"],
    )
    evidence_ids = {entry.evidence_id for entry in open_ledger(inv)}
    for resolution in verdict.get("ledger_resolutions") or []:
        if (
            isinstance(resolution, dict)
            and resolution.get("evidence_id") in evidence_ids
            and resolution.get("explanation")
        ):
            for entry in inv.ledger:
                if entry.evidence_id == resolution["evidence_id"]:
                    entry.resolved_by_critic = str(resolution["explanation"])[:300]

    last_round = state["current_round"] == state["max_rounds"]
    unresolved = open_ledger(inv, verdict["hypothesis_id"])
    if verdict.get("decision", "accept") == "accept" and (not unresolved or last_round):
        return {"verdict": verdict, "route": "finalize"}
    if last_round:
        return {"verdict": verdict, "route": "finalize"}

    assignments = {}
    for request in verdict.get("requests") or []:
        if not isinstance(request, dict):
            continue
        if inv.cfg.architecture == "multi_merged":
            specialist = "investigator"
        else:
            specialist = (
                request.get("specialist")
                if request.get("specialist") in ("logs", "metrics", "changes")
                else None
            )
        if specialist:
            assignments[specialist] = str(request.get("ask") or DEFAULT_ASK)
    if unresolved and not assignments:
        instruction = "Explain or refute these contradictions: " + "; ".join(
            entry.evidence_id for entry in unresolved
        )
        assignments = (
            {"investigator": instruction}
            if inv.cfg.architecture == "multi_merged"
            else {"logs": instruction, "metrics": instruction}
        )
    return {
        "assignments": assignments or state["assignments"],
        "current_round": state["current_round"] + 1,
        "verdict": verdict,
        "route": "evidence",
    }


def _finalize(state: WorkflowState) -> dict:
    inv = state["inv"]
    cfg = inv.cfg
    policy = inv.policy
    verdict = state["verdict"]
    role = "critic" if cfg.critic else "conclude"
    hypothesis_id = verdict["hypothesis_id"]
    root = next(
        (hypothesis for hypothesis in inv.hypotheses if hypothesis.id == hypothesis_id),
        None,
    )
    signals = ConfidenceSignals(verbal=verdict.get("confidence"))
    if root is not None:
        signals.evidence_margin = evidence_margin(inv, root.id)
        agree = 1
        for sample in range(policy["critic"]["samples_for_consistency"] - 1):
            sample_verdict = _decide(
                inv,
                role,
                state["max_rounds"],
                state["max_rounds"],
                temperature=policy["critic"]["sample_temperature"],
                sample=sample + 1,
            )
            agree += sample_verdict["hypothesis_id"] == hypothesis_id
        signals.self_consistency = agree / policy["critic"]["samples_for_consistency"]
    report = finish(
        inv,
        root,
        verdict["ranking"],
        signals,
        note=str(verdict.get("reason", "")),
    )
    return {"report": report, "result": result_of(inv, report)}


def _finish_capped(state: WorkflowState) -> dict:
    inv = state["inv"]
    error = state.get("error", "The investigation reached its configured budget.")
    report = finish(
        inv,
        None,
        ranking_by_evidence(inv),
        ConfidenceSignals(),
        capped=True,
        note=error,
    )
    return {"report": report, "result": result_of(inv, report, error=error)}


def _guard_budget(node: Callable[[WorkflowState], dict]) -> Callable[[WorkflowState], dict]:
    def guarded(state: WorkflowState) -> dict:
        try:
            return node(state)
        except BudgetExceeded as error:
            return {"error": str(error), "route": "capped"}

    return guarded


def build_graph():
    workflow = StateGraph(WorkflowState)
    workflow.add_node("supervisor", _guard_budget(_supervisor))
    workflow.add_node("evidence_round", _guard_budget(_evidence_round))
    workflow.add_node("critic", _guard_budget(_critic_round))
    workflow.add_node("finalize", _guard_budget(_finalize))
    workflow.add_node("finish_capped", _finish_capped)
    workflow.add_edge(START, "supervisor")
    workflow.add_conditional_edges(
        "supervisor",
        lambda state: state["route"],
        {"evidence": "evidence_round", "end": END, "capped": "finish_capped"},
    )
    workflow.add_conditional_edges(
        "evidence_round",
        lambda state: state["route"],
        {"critic": "critic", "finalize": "finalize", "capped": "finish_capped"},
    )
    workflow.add_conditional_edges(
        "critic",
        lambda state: state["route"],
        {"evidence": "evidence_round", "finalize": "finalize", "capped": "finish_capped"},
    )
    workflow.add_conditional_edges(
        "finalize",
        lambda state: "end" if "result" in state else "capped",
        {"end": END, "capped": "finish_capped"},
    )
    workflow.add_edge("finish_capped", END)
    return workflow.compile()


def run_multi(inv: Investigation) -> Result:
    return build_graph().invoke({"inv": inv})["result"]
