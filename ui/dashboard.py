"""Operator dashboard for investigations, experiment runs, evidence review, and results."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
import streamlit as st
import yaml

# Streamlit may put ui/ rather than the repository root on sys.path.
ROOT = Path(__file__).resolve().parents[1]
if not sys.path or Path(sys.path[0]).resolve() != ROOT:
    sys.path.insert(0, str(ROOT))

from agent.llm import load_dotenv
from eval.annotations import (
    ANNOTATORS,
    LABELS,
    agreement,
    load_items,
    load_labels,
    prepare_items,
    save_label,
)

load_dotenv()
API = os.environ.get("INVESTIGATOR_API", "http://localhost:8080").rstrip("/")
RUNS = ROOT / "results" / "runs"
RESULTS = ROOT / "results"
ANNOTATIONS_PATH = Path(os.environ.get("AII_ANNOTATIONS_DIR", "results/annotations"))
ANNOTATIONS = ANNOTATIONS_PATH if ANNOTATIONS_PATH.is_absolute() else ROOT / ANNOTATIONS_PATH
USERS = yaml.safe_load((ROOT / "agent" / "users.yaml").read_text(encoding="utf-8")) or {}

st.set_page_config(
    page_title="AI Incident Investigator",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
      --ink: #17263d;
      --muted: #5e6f86;
      --line: #dfe7f1;
      --surface: #ffffff;
      --canvas: #f3f6fa;
      --blue: #2857a4;
      --teal: #087f83;
      --shadow: 0 8px 24px rgba(24, 43, 71, .06);
    }
    .stApp {
      background: var(--canvas);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    [data-testid="stHeader"] { background: rgba(243, 246, 250, .94); }
    [data-testid="stAppViewContainer"] .main .block-container {
      max-width: 1560px;
      padding: 2rem 2.25rem 3.25rem;
    }
    [data-testid="stSidebar"] {
      background: linear-gradient(180deg, #142744 0%, #101d33 100%);
      border-right: 1px solid rgba(255, 255, 255, .08);
      color: #eaf0fa;
    }
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding: 1.1rem .9rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
      color: #eaf0fa;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] * { color: #b8c5d9; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] code {
      border: 1px solid rgba(255, 255, 255, .14);
      background: rgba(255, 255, 255, .1);
      color: #f8fbff;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] { gap: .25rem; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label {
      border-radius: 9px;
      padding: .38rem .5rem;
      transition: background .15s ease;
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
      background: rgba(255, 255, 255, .08);
    }
    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
      background: rgba(113, 160, 237, .18);
    }
    .brand { color: #f8fbff; font-size: 1.13rem; font-weight: 750; letter-spacing: -.025em; }
    .brand-sub { color: #b8c5d9; font-size: .82rem; margin: .2rem 0 1.4rem; }
    .eyebrow {
      color: var(--teal);
      font-weight: 750;
      font-size: .72rem;
      letter-spacing: .12em;
      text-transform: uppercase;
      margin-bottom: .35rem;
    }
    .page-title {
      color: var(--ink);
      font-size: clamp(1.75rem, 3vw, 2.25rem);
      font-weight: 760;
      letter-spacing: -.04em;
      line-height: 1.15;
      margin: .1rem 0 .4rem;
    }
    .page-subtitle { color: var(--muted); font-size: 1rem; line-height: 1.55; margin-bottom: 1.5rem; }
    h2, h3 { color: var(--ink); letter-spacing: -.02em; }
    div[data-testid="stMetric"] {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 1rem 1.15rem;
      min-height: 6rem;
      box-shadow: var(--shadow);
    }
    div[data-testid="stMetricLabel"] { color: var(--muted); font-weight: 600; }
    div[data-testid="stMetricValue"] { color: var(--ink); font-weight: 720; }
    .stButton > button {
      border-radius: 9px;
      font-weight: 650;
      min-height: 2.55rem;
      padding: .45rem 1rem;
      transition: border-color .15s ease, box-shadow .15s ease, transform .15s ease;
    }
    .stButton > button:hover { border-color: var(--blue); box-shadow: 0 4px 12px rgba(40, 87, 164, .14); }
    .stButton > button:focus-visible { outline: 3px solid rgba(40, 87, 164, .3); outline-offset: 2px; }
    .stTextInput input, .stTextArea textarea, [data-baseweb="select"] > div { border-radius: 9px; }
    [data-testid="stExpander"] {
      border: 1px solid var(--line);
      border-radius: 11px;
      background: var(--surface);
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
      border-color: var(--line);
      border-radius: 14px;
      background: var(--surface);
      box-shadow: 0 3px 12px rgba(24, 43, 71, .035);
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
      border-color: transparent;
      background: transparent;
      box-shadow: none;
    }
    [data-testid="stDataFrame"] {
      border: 1px solid var(--line);
      border-radius: 12px;
      overflow: hidden;
      background: var(--surface);
    }
    [data-testid="stAlert"] { border-radius: 11px; }
    .section-heading { color: var(--ink); font-weight: 720; font-size: 1.08rem; margin: .35rem 0 .5rem; }
    .small-note { color: #b8c5d9; font-size: .82rem; line-height: 1.5; }
    .stTabs [data-baseweb="tab-list"] { gap: .35rem; border-bottom: 1px solid var(--line); }
    .stTabs [data-baseweb="tab"] {
      background: transparent;
      border-radius: 9px 9px 0 0;
      color: var(--muted);
      padding: .62rem 1rem;
    }
    .stTabs [aria-selected="true"] { background: var(--surface); color: var(--blue); }
    hr { border-color: var(--line); }
    [data-testid="stSidebar"] hr { border-color: rgba(255, 255, 255, .14); }
    @media (max-width: 760px) {
      [data-testid="stAppViewContainer"] .main .block-container { padding: 1.25rem 1rem 2rem; }
      .page-subtitle { font-size: .93rem; margin-bottom: 1.1rem; }
    }
    footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


class DashboardError(RuntimeError):
    """A user-displayable API or local-data error."""


def api_request(method: str, path: str, *, payload: dict | None = None, headers: dict | None = None,
                timeout: float = 10) -> Any:
    try:
        response = httpx.request(method, f"{API}{path}", json=payload, headers=headers, timeout=timeout)
    except httpx.HTTPError as error:
        raise DashboardError(f"Backend is unavailable at {API}: {error}") from error
    if response.is_error:
        detail = response.text[:500] or response.reason_phrase
        raise DashboardError(f"Backend returned {response.status_code}: {detail}")
    try:
        return response.json()
    except ValueError as error:
        raise DashboardError("Backend returned an invalid response.") from error


def _read_scores(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return pd.DataFrame(rows)


def _header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="eyebrow">{eyebrow}</div><div class="page-title">{title}</div>'
        f'<div class="page-subtitle">{subtitle}</div>',
        unsafe_allow_html=True,
    )


def _evidence_table(evidence: list[dict]) -> None:
    if not evidence:
        st.info("No evidence was cited for this investigation.")
        return
    rows = []
    for item in evidence:
        provenance = item.get("provenance") or {}
        structural = item.get("structural", "unknown")
        verdict = item.get("verdict")
        usable = (
            structural == "valid"
            and verdict in ("SUPPORTS", "CONTRADICTS")
            and ((item.get("claimed") == "supports") == (verdict == "SUPPORTS"))
            and item.get("precedes_symptom") is not False
        )
        rows.append({
            "ID": item.get("id", ""),
            "Specialist": item.get("agent", ""),
            "Hypothesis": item.get("hypothesis_id", ""),
            "Claim": item.get("claimed", ""),
            "Structural check": structural,
            "Verifier verdict": verdict or "Pending",
            "Before symptom": item.get("precedes_symptom"),
            "Usable": usable,
            "Evidence summary": item.get("summary", ""),
            "Source tool": provenance.get("tool", ""),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def _render_trace(trace: list[dict]) -> None:
    if not trace:
        st.info("No reasoning trace is available.")
        return
    for event in trace:
        kind = event.get("kind", "event")
        title = f"{event.get('t', 0):>6}s · {kind.replace('_', ' ').title()}"
        with st.expander(title, expanded=False):
            if kind == "tool":
                st.markdown(f"**{event.get('agent', 'agent')}** called `{event.get('tool', 'tool')}`")
                st.code(json.dumps(event.get("args", {}), indent=2), language="json")
                st.write(event.get("summary", ""))
            elif kind == "plan":
                hypotheses = event.get("hypotheses") or []
                st.write("; ".join(
                    f"{h.get('cause_type')} in {h.get('service')} ({h.get('id')})" for h in hypotheses
                ) or "No hypotheses were returned.")
                st.json(event.get("assignments") or {})
            else:
                details = {key: value for key, value in event.items() if key not in ("t", "kind")}
                st.json(details)


def _render_approval(inv_id: str, data: dict) -> None:
    proposal = data.get("proposal")
    if not proposal:
        if data.get("status") == "needs_review":
            st.warning("The confidence gate requested human review; no action is available to approve.")
        return
    st.markdown("### Approval required")
    st.warning(
        f"**{proposal.get('action', 'Action')} {proposal.get('target', '')}**  \n"
        f"Parameters: `{json.dumps(proposal.get('params') or {})}`  \n"
        f"Expires: {proposal.get('expires_at', 'unknown')}"
    )
    st.caption("Review the target, action, parameters, expiry, and current system state before approving.")
    if data.get("status") != "awaiting_approval":
        st.info(f"This proposal is currently **{data.get('status', 'not pending')}**.")
        return
    users = [user for user, role in USERS.items() if role == "approver"]
    selected_user = st.selectbox("Approver identity (demo)", ["Select approver…", *users], key=f"user-{inv_id}")
    reviewed = st.checkbox(
        "I reviewed this exact proposal and its displayed preconditions.",
        key=f"review-{inv_id}",
    )
    approve_col, reject_col = st.columns(2)
    if approve_col.button("Approve action", type="primary", key=f"approve-{inv_id}",
                          disabled=not reviewed or selected_user == "Select approver…"):
        try:
            result = api_request(
                "POST", f"/investigations/{inv_id}/approve",
                payload={"hash": data.get("proposal_hash")},
                headers={"X-User": selected_user},
                timeout=30,
            )
            st.success(f"Approval submitted for {result.get('approved', 'proposal')}. Refresh to view execution.")
        except DashboardError as error:
            st.error(str(error))
    if reject_col.button("Reject action", key=f"reject-{inv_id}",
                         disabled=selected_user == "Select approver…"):
        try:
            result = api_request(
                "POST", f"/investigations/{inv_id}/reject",
                payload={"reason": "Rejected in dashboard"},
                headers={"X-User": selected_user},
            )
            st.success("Proposal rejected. The investigation was closed without executing the action.")
        except DashboardError as error:
            st.error(str(error))
    st.caption(
        "This dashboard identity is for local demonstration only. It is not authentication; "
        "place real authentication in front of the API before shared use."
    )


def _render_investigate() -> None:
    _header("Incident response", "Investigate an incident", "Start from a recorded snapshot or review an open investigation.")
    health = None
    try:
        health = api_request("GET", "/health", timeout=3)
    except DashboardError as error:
        st.error(f"{error}. Start the API with `python -m uvicorn backend.app:app --port 8080`.")
    if health is not None:
        st.success(f"Backend connected · {health.get('investigations', 0)} investigation(s) in this process")

    snapshot_paths = sorted(
        str(path.relative_to(ROOT)) for path in (ROOT / "snapshots").glob("*/sc-*")
        if (path / "alert.json").is_file()
    )
    with st.container(border=True):
        st.markdown('<div class="section-heading">Start a snapshot investigation</div>', unsafe_allow_html=True)
        if not snapshot_paths:
            st.info("No snapshots found. Generate them with `python -m scenarios.generator` and `python -m recorder.simulate`.")
        else:
            form_col, config_col, action_col = st.columns([3, 1, 1])
            with form_col:
                selected_snapshot = st.selectbox("Incident snapshot", snapshot_paths, key="snapshot-choice")
            with config_col:
                config = st.selectbox("Agent configuration", ["C2", "C0", "C1", "A1", "A2", "A3", "A4", "A5", "A6"])
            with action_col:
                st.write("")
                st.write("")
                start = st.button("Start investigation", type="primary", use_container_width=True)
            if start:
                try:
                    started = api_request(
                        "POST", "/investigations/snapshot",
                        payload={"snapshot": selected_snapshot, "config": config},
                    )
                    st.session_state["selected-investigation"] = started["id"]
                    st.success(f"Investigation started: {started['id']}")
                except (DashboardError, KeyError) as error:
                    st.error(str(error))

    try:
        investigations = api_request("GET", "/investigations", timeout=5)
    except DashboardError:
        investigations = []
    if not investigations:
        st.info("No investigations are available yet. Start one above or connect the Alertmanager webhook.")
        return

    investigations = list(reversed(investigations))
    ids = [str(item.get("id", "")) for item in investigations]
    preferred = st.session_state.get("selected-investigation")
    index = ids.index(preferred) if preferred in ids else 0
    selected_id = st.selectbox("Investigation", ids, index=index, key="investigation-choice")
    st.session_state["selected-investigation"] = selected_id
    refresh_col, _ = st.columns([1, 5])
    refresh = refresh_col.button("Refresh status", key="refresh-investigation")
    if refresh:
        st.rerun()
    try:
        data = api_request("GET", f"/investigations/{selected_id}", timeout=10)
    except DashboardError as error:
        st.error(str(error))
        return

    status = str(data.get("status", "unknown"))
    status_col, snapshot_col, created_col = st.columns(3)
    status_col.metric("Status", status.replace("_", " ").title())
    snapshot_col.metric("Source", Path(data.get("snapshot") or "Live alert").name)
    created_col.metric("Created", str(data.get("created", "—"))[:19].replace("T", " "))

    if status in ("investigating", "executing"):
        st.info("Work is still in progress. Use **Refresh status** to check again.")
    if data.get("error"):
        st.error(f"Investigation failed: {data['error']}")

    report_tab, evidence_tab, trace_tab, action_tab = st.tabs(
        ["Report", "Evidence & ledger", "Reasoning trail", "Approval & audit"]
    )
    with report_tab:
        if data.get("markdown"):
            st.markdown(data["markdown"])
        else:
            st.info("The report will appear when the investigation finishes.")
    with evidence_tab:
        _evidence_table(data.get("evidence") or [])
        ledger = data.get("ledger") or []
        st.markdown("#### Contradiction ledger")
        if ledger:
            st.dataframe(pd.DataFrame(ledger), use_container_width=True, hide_index=True)
        else:
            st.caption("No unresolved contradiction entries.")
    with trace_tab:
        _render_trace(data.get("trace") or [])
    with action_tab:
        _render_approval(selected_id, data)
        audit = data.get("audit") or []
        st.markdown("#### Audit history")
        if audit:
            st.dataframe(pd.DataFrame(audit), use_container_width=True, hide_index=True)
        else:
            st.caption("No approval or execution events have been recorded.")


@st.fragment(run_every="45s")
def _render_live_dashboard() -> None:
    _header(
        "Live operations",
        "Investigation activity",
        "Monitor API-backed snapshot and live-alert investigations as they progress.",
    )
    st.caption(
        "Auto-refreshes every 45 seconds. Live incidents have no ground-truth labels, "
        "so this page shows operational outcomes, not research accuracy."
    )
    try:
        records = api_request("GET", "/investigations", timeout=8)
    except DashboardError as error:
        st.error(f"{error}. The dashboard will retry automatically.")
        return
    if not isinstance(records, list):
        st.error("Backend returned an invalid investigation list.")
        return
    if not records:
        st.info("No investigations have reached the backend yet.")
        return

    frame = pd.DataFrame(records)
    status = frame.get("status", pd.Series(dtype=str)).fillna("unknown").astype(str)
    action_status = frame.get("action_status", pd.Series(dtype=str)).fillna("").astype(str)
    active = int(status.isin({"investigating", "executing"}).sum())
    waiting = int(status.eq("awaiting_approval").sum())
    resolved = int(action_status.eq("resolved").sum())
    review_or_failed = int(status.isin({"needs_review", "failed", "interrupted"}).sum())

    total_tokens = sum(float(value) for value in frame.get("tokens", []) if pd.notna(value))
    total_llm_calls = sum(float(value) for value in frame.get("llm_calls", []) if pd.notna(value))
    latencies = [float(value) for value in frame.get("latency_s", []) if pd.notna(value)]
    cost_totals: dict[str, float] = {}
    for record in records:
        currency = record.get("cost_currency")
        amount_key = "cost_inr" if currency == "INR" else "cost_usd" if currency == "USD" else None
        amount = record.get(amount_key) if amount_key else None
        if amount is not None:
            cost_totals[currency] = cost_totals.get(currency, 0.0) + float(amount)
    cost_text = " · ".join(f"{currency} {amount:.2f}" for currency, amount in sorted(cost_totals.items())) or "—"

    metric_cols = st.columns(5)
    metric_cols[0].metric("Investigations", f"{len(records):,}")
    metric_cols[1].metric("In progress", f"{active:,}")
    metric_cols[2].metric("Awaiting approval", f"{waiting:,}")
    metric_cols[3].metric("Actions verified", f"{resolved:,}")
    metric_cols[4].metric("Review / failed", f"{review_or_failed:,}")

    usage_cols = st.columns(4)
    usage_cols[0].metric("LLM calls", f"{int(total_llm_calls):,}")
    usage_cols[1].metric("Tokens", f"{int(total_tokens):,}")
    usage_cols[2].metric("Avg. latency", f"{sum(latencies) / len(latencies):.1f} s" if latencies else "—")
    usage_cols[3].metric("Recorded model cost", cost_text)

    chart_cols = st.columns(2)
    with chart_cols[0]:
        st.markdown("#### Investigations by status")
        status_counts = (
            status.value_counts()
            .rename_axis("Status")
            .reset_index(name="Investigations")
        )
        st.bar_chart(status_counts, x="Status", y="Investigations")
    with chart_cols[1]:
        st.markdown("#### Investigation activity by hour")
        if "created" in frame:
            timeline = frame.assign(
                started_at=pd.to_datetime(frame["created"], utc=True, errors="coerce")
            ).dropna(subset=["started_at"])
            if not timeline.empty:
                activity = (
                    timeline.assign(
                        started_at=timeline["started_at"].dt.tz_localize(None).dt.floor("h")
                    )
                    .groupby("started_at", as_index=False)["id"]
                    .count()
                    .rename(columns={"id": "Investigations started"})
                )
                activity["Hour (UTC)"] = activity["started_at"].dt.strftime("%b %d %H:%M UTC")
                st.bar_chart(activity, x="Hour (UTC)", y="Investigations started")
            else:
                st.info("No valid investigation timestamps are available.")
        else:
            st.info("Investigation timestamps are not available.")

    display = frame.copy()
    display["incident"] = display.get("snapshot", pd.Series(index=display.index, dtype=str)).fillna(
        display.get("key", pd.Series(index=display.index, dtype=str))
    )
    display["recorded_cost"] = [
        f"{record['cost_currency']} {record['cost_inr' if record.get('cost_currency') == 'INR' else 'cost_usd']:.4f}"
        if record.get("cost_currency") in ("INR", "USD")
        and record.get("cost_inr" if record.get("cost_currency") == "INR" else "cost_usd") is not None
        else "—"
        for record in records
    ]
    display = display.rename(columns={
        "id": "Investigation",
        "created": "Started",
        "status": "Status",
        "config": "Config",
        "cause_service": "Service",
        "cause_type": "Likely cause",
        "gate_result": "Gate",
        "action_status": "Action status",
        "tokens": "Tokens",
        "latency_s": "Latency (s)",
    })
    st.markdown("#### Recent investigation results")
    columns = [
        column for column in (
            "Started", "Investigation", "incident", "Status", "Config", "Service",
            "Likely cause", "Gate", "Action status", "Tokens", "Latency (s)", "recorded_cost",
        ) if column in display
    ]
    st.dataframe(display[columns], use_container_width=True, hide_index=True)
    st.caption("Batch experiment runs remain available in the Experiment runs workspace.")


def _render_runs() -> None:
    _header("Evaluation", "Experiment runs", "Explore per-case outcomes, agent reports, evidence checks, and traces.")
    run_names = sorted(path.name for path in RUNS.glob("*") if path.is_dir())
    if not run_names:
        st.info("No experiment runs found. Run `python -m eval.experiment --steps dev` to create development runs.")
        return
    selected_run = st.selectbox("Run", run_names, index=len(run_names) - 1)
    base = RUNS / selected_run
    scores = _read_scores(base / "scores.jsonl")
    manifest_path = base / "run.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        st.caption(
            f"Provider: **{manifest.get('provider', 'unknown')}** · "
            f"Model: **{manifest.get('model', 'unknown')}** · "
            f"Split: **{manifest.get('split', 'unknown')}**"
        )
    if scores.empty:
        st.warning("This run folder does not contain scored cases yet.")
        return
    metric_cols = st.columns(4)
    metric_cols[0].metric("Investigations", f"{len(scores):,}")
    metric_cols[1].metric("Joint accuracy", f"{scores['joint_correct'].mean():.1%}")
    metric_cols[2].metric("Answered", f"{scores['answered'].mean():.1%}")
    metric_cols[3].metric("Avg. tokens", f"{scores['tokens'].mean():,.0f}")
    cases = sorted(
        str(path.relative_to(base)) for path in base.glob("sc-*/r*")
        if (path / "report.md").is_file()
    )
    if not cases:
        st.info("No per-investigation reports were found for this run.")
        st.dataframe(scores, use_container_width=True, hide_index=True)
        return
    st.markdown("#### Case outcomes")
    display_columns = [c for c in ("scenario", "run", "pred_service", "pred_type", "joint_correct",
                                   "answered", "tokens", "latency_s", "cost_usd") if c in scores.columns]
    st.dataframe(scores[display_columns], use_container_width=True, hide_index=True)
    selected_case = st.selectbox("Open investigation", cases)
    case_dir = base / selected_case
    sid, run = Path(selected_case).parts
    row = scores[(scores["scenario"] == sid) & (scores["run"] == int(run[1:]))]
    if not row.empty:
        actual = row.iloc[0]
        if bool(actual["joint_correct"]):
            st.success(f"Prediction matches the recorded label: {actual['pred_type']} in {actual['pred_service']}.")
        else:
            st.error(
                f"Prediction differs from the recorded label: predicted {actual['pred_type']} in "
                f"{actual['pred_service']}; label is {actual['true_type']} in {actual['true_service']}."
            )
    report, evidence, trace = st.tabs(["Report", "Evidence", "Trace"])
    with report:
        st.markdown((case_dir / "report.md").read_text(encoding="utf-8"))
    with evidence:
        evidence_path = case_dir / "evidence.json"
        _evidence_table(json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.exists() else [])
        ledger_path = case_dir / "ledger.json"
        if ledger_path.exists():
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
            st.markdown("#### Contradiction ledger")
            if ledger:
                st.dataframe(pd.DataFrame(ledger), use_container_width=True, hide_index=True)
            else:
                st.caption("No entries.")
    with trace:
        trace_path = case_dir / "trace.jsonl"
        trace_rows = [json.loads(line) for line in trace_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        _render_trace(trace_rows)


def _render_labels() -> None:
    _header("Research quality", "Evidence annotation", "Collect independent, blind relevance labels for the development-set verifier.")
    items_path = ANNOTATIONS / "items.jsonl"
    if not items_path.exists():
        st.info(
            "Prepare a deterministic sample of 150 unique C2 development evidence items. "
            "The item view hides the verifier's verdict and ground-truth labels."
        )
        if st.button("Prepare 150-item annotation set", type="primary"):
            try:
                items = prepare_items(
                    run_dir=RUNS / "sarvam-study" / "C2-dev",
                    out_dir=ANNOTATIONS,
                )
                st.success(f"Prepared {len(items)} items in `{items_path.relative_to(ROOT)}`.")
                st.rerun()
            except (OSError, ValueError) as error:
                st.error(f"Could not prepare the annotation set: {error}")
        return

    items = load_items(ANNOTATIONS)
    item_by_id = {item["id"]: item for item in items}
    annotator = st.selectbox("Annotator workspace", ANNOTATORS, format_func=lambda value: value.replace("-", " ").title())
    labels = load_labels(annotator, ANNOTATIONS)
    done = len(set(labels) & set(item_by_id))
    st.progress(done / len(items) if items else 0.0, text=f"{done} of {len(items)} items labeled")
    st.caption(
        "Annotators see only the hypothesis and raw tool evidence. The verifier verdict and scenario ground truth "
        "are withheld from this screen. Use separate annotators and do not share labels until both have finished."
    )
    remaining = [item_id for item_id in sorted(item_by_id) if item_id not in labels]
    options = remaining or sorted(item_by_id)
    if not options:
        st.warning("The annotation set is empty.")
        return
    chosen = st.selectbox(
        "Evidence item",
        options,
        format_func=lambda item_id: (
            f"{item_by_id[item_id]['scenario']} · {item_by_id[item_id]['evidence_id']} · "
            f"{item_by_id[item_id]['tool']}"
        ),
    )
    item = item_by_id[chosen]
    hypothesis = item.get("hypothesis") or {}
    with st.container(border=True):
        st.markdown(
            f"**Candidate:** {hypothesis.get('cause_type', 'unknown')} in "
            f"{hypothesis.get('service', 'unknown')}  \n"
            f"**Hypothesis detail:** {hypothesis.get('description') or 'No description'}  \n"
            f"**Specialist claim:** {item.get('claimed', 'unknown')}  \n"
            f"**Evidence summary:** {item.get('summary', '')}"
        )
        st.caption(f"Source: {item.get('tool', 'unknown')} · Scenario: {item.get('scenario', 'unknown')}")
        with st.expander("Inspect the raw tool result"):
            st.code(item.get("raw_excerpt", "No raw excerpt available."), language="json")

    existing = labels.get(chosen) or {}
    selected_label = st.selectbox(
        "Your assessment",
        LABELS,
        index=LABELS.index(existing["label"]) if existing.get("label") in LABELS else 0,
        format_func=lambda value: value.title(),
    )
    reason = st.text_area("Reason (optional)", value=existing.get("reason", ""), max_chars=1000)
    if st.button("Save label", type="primary", key=f"save-label-{annotator}-{chosen}"):
        try:
            save_label(chosen, annotator, selected_label, reason, ANNOTATIONS)
            st.success("Label saved to the local annotation file.")
            st.rerun()
        except (OSError, ValueError) as error:
            st.error(f"Could not save this label: {error}")

    if all(len(set(load_labels(name, ANNOTATIONS)) & set(item_by_id)) == len(item_by_id) for name in ANNOTATORS):
        metrics = agreement(ANNOTATIONS)
        st.markdown("#### Agreement summary")
        metrics_cols = st.columns(4)
        metrics_cols[0].metric("Paired items", str(metrics["paired"]))
        metrics_cols[1].metric(
            "Human Cohen's κ",
            "Pending" if metrics["cohen_kappa"] is None else f"{metrics['cohen_kappa']:.3f}",
        )
        metrics_cols[2].metric(
            "Verifier vs A",
            "Pending" if metrics["verifier_vs_annotator_a"] is None else f"{metrics['verifier_vs_annotator_a']:.3f}",
        )
        metrics_cols[3].metric(
            "Verifier vs B",
            "Pending" if metrics["verifier_vs_annotator_b"] is None else f"{metrics['verifier_vs_annotator_b']:.3f}",
        )
        st.caption(
            f"Verifier comparisons available for {metrics['verifier_comparable_items']} paired items. "
            "Interpret agreement with the annotation protocol and sample size; κ alone does not establish verifier quality."
        )


def _render_results() -> None:
    _header("Research", "Results & reports", "Review generated experiment summaries, figures, and reproducibility artifacts.")
    reports = sorted(RESULTS.glob("report-*.md"))
    if not reports:
        st.info("No reports found. Run `python -m eval.analysis.results --split test` after scoring.")
        return
    chosen = st.selectbox("Report", reports, format_func=lambda path: path.stem.replace("report-", "").title())
    report_text = chosen.read_text(encoding="utf-8")
    if "offline" in report_text.lower() and "pipeline check only" in report_text.lower():
        st.warning("This report uses the offline stand-in and is a pipeline check, not a research result.")
    report_text = re.sub(r"(?m)^\s*!\[[^\]]*\]\([^)]+\)\s*$\n?", "", report_text)
    st.markdown(report_text)
    split = chosen.stem.removeprefix("report-")
    figures = sorted(RESULTS.glob(f"fig_*{split}.png"))
    if figures:
        st.markdown("#### Static research figures")
        image_cols = st.columns(len(figures))
        for column, figure in zip(image_cols, figures):
            column.image(str(figure), caption=figure.stem.replace("_", " ").title(), use_container_width=True)
        st.caption("These charts are generated from saved experiment results; live activity is shown in Investigation activity.")
    else:
        st.caption("No generated figures were found for this report.")


st.sidebar.markdown('<div class="brand">🛡️ Incident Investigator</div>', unsafe_allow_html=True)
st.sidebar.markdown('<div class="brand-sub">Evidence-led incident response</div>', unsafe_allow_html=True)
page = st.sidebar.radio(
    "WORKSPACE",
    ["Investigate", "Investigation activity", "Experiment runs", "Evidence labels", "Results"],
)
st.sidebar.divider()
st.sidebar.caption(f"API endpoint\n\n`{API}`")
st.sidebar.caption(
    f"Model provider: `{os.environ.get('LLM_PROVIDER', 'offline')}`  \n"
    f"Model: `{os.environ.get('LLM_MODEL') or 'offline heuristic'}`"
)
st.sidebar.markdown(
    '<div class="small-note">Local research demo · Actions require explicit approval</div>',
    unsafe_allow_html=True,
)

if page == "Investigate":
    _render_investigate()
elif page == "Investigation activity":
    _render_live_dashboard()
elif page == "Experiment runs":
    _render_runs()
elif page == "Evidence labels":
    _render_labels()
else:
    _render_results()
