"""Runtime state shared by the LangGraph investigation workflows."""
from __future__ import annotations

from typing import Literal, TypedDict

from agent.common import Investigation, Result
from agent.state import ConfidenceSignals, Hypothesis, Report


class WorkflowState(TypedDict, total=False):
    inv: Investigation
    assignments: dict[str, str]
    current_round: int
    max_rounds: int
    verdict: dict
    root: Hypothesis | None
    ranking: list[str]
    signals: ConfidenceSignals
    note: str
    report: Report
    result: Result
    route: Literal["evidence", "critic", "finalize", "capped", "end"]
    error: str
    capped: bool
