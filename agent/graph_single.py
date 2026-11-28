"""LangGraph workflow for the single-agent baseline (C0; C1 adds validation)."""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from agent.common import (
    Investigation,
    Result,
    add_hypothesis,
    evidence_margin,
    finish,
    make_evidence,
    prompt,
    react,
    result_of,
    tools_for,
    validate,
)
from agent.graph_state import WorkflowState
from agent.llm import BudgetExceeded, parse_json
from agent.state import ConfidenceSignals
from tools.toolkit import ALL_TOOLS


def _key(data: dict) -> tuple[str, str]:
    return (str(data.get("service", "")).lower(), str(data.get("cause_type", "")).lower())


def _investigate(state: WorkflowState) -> dict:
    inv = state["inv"]
    cfg = inv.cfg
    permitted = tools_for(cfg, ALL_TOOLS)
    max_steps = cfg.caps.tool_calls
    system = prompt("single", tools=inv.toolkit.specs(permitted), max_steps=max_steps)
    alert = inv.alert
    task = (f"Alert {alert['labels']['alertname']} fired on {alert['labels']['service']}: "
            f"{alert['annotations']['summary']}. Investigate and report the root cause.")
    try:
        final, messages = react(inv, "single", "single", system, task, permitted, max_steps)
        root = add_hypothesis(inv, final.get("root_cause") or {}, "single")
        hypothesis_map = {"root": root.id if root else "", "h1": root.id if root else ""}
        for index, alternative in enumerate((final.get("alternatives") or [])[:2], start=1):
            hypothesis = add_hypothesis(inv, alternative, "single") if isinstance(alternative, dict) else None
            if hypothesis:
                hypothesis_map[f"alt{index}"] = hypothesis.id
        validate(inv, make_evidence(inv, final.get("evidence") or [], "single", hypothesis_map))

        try:
            verbal = min(1.0, max(0.0, float(final.get("confidence"))))
        except (TypeError, ValueError):
            verbal = None
        signals = ConfidenceSignals(verbal=verbal)
        if root is not None:
            signals.evidence_margin = evidence_margin(inv, root.id)
        if cfg.gate and root is not None and len(messages) >= 2:
            agree = 1
            for sample in range(2):
                sample_messages = [dict(message) for message in messages[:-1]]
                sample_messages[-1]["content"] += "\n\nReply now with your final JSON answer."
                text = inv.llm.complete(
                    "single",
                    system,
                    sample_messages,
                    temperature=inv.policy["critic"]["sample_temperature"],
                    context={
                        "role": "single",
                        "agent": "single",
                        "toolkit": inv.toolkit,
                        "phase": "final",
                        "messages": sample_messages,
                        "sample": sample + 1,
                        "temperature": 0.7,
                        "permitted": permitted,
                        "steps": max_steps,
                    },
                )
                try:
                    alternate_final = parse_json(text).get("final", {})
                    agree += _key(alternate_final.get("root_cause") or {}) == (
                        root.service.value,
                        root.cause_type.value,
                    )
                except (ValueError, AttributeError):
                    pass
            signals.self_consistency = agree / 3
        return {
            "root": root,
            "ranking": [hypothesis.id for hypothesis in inv.hypotheses],
            "signals": signals,
            "note": str(final.get("summary", ""))[:1500],
        }
    except BudgetExceeded as error:
        return {"capped": True, "error": str(error)}


def _finish_report(state: WorkflowState) -> dict:
    inv = state["inv"]
    report = finish(
        inv,
        state.get("root"),
        state.get("ranking", []),
        state.get("signals", ConfidenceSignals()),
        note=state.get("note", ""),
    )
    return {"report": report, "result": result_of(inv, report)}


def _finish_capped(state: WorkflowState) -> dict:
    inv = state["inv"]
    error = state.get("error", "The investigation reached its configured budget.")
    report = finish(
        inv,
        None,
        [hypothesis.id for hypothesis in inv.hypotheses],
        ConfidenceSignals(),
        capped=True,
        note=error,
    )
    return {"report": report, "result": result_of(inv, report, error=error)}


def build_graph():
    workflow = StateGraph(WorkflowState)
    workflow.add_node("investigate", _investigate)
    workflow.add_node("finish_report", _finish_report)
    workflow.add_node("finish_capped", _finish_capped)
    workflow.add_edge(START, "investigate")
    workflow.add_conditional_edges(
        "investigate",
        lambda state: "finish_capped" if state.get("capped") else "finish_report",
        {"finish_capped": "finish_capped", "finish_report": "finish_report"},
    )
    workflow.add_edge("finish_report", END)
    workflow.add_edge("finish_capped", END)
    return workflow.compile()


def run_single(inv: Investigation) -> Result:
    return build_graph().invoke({"inv": inv})["result"]
