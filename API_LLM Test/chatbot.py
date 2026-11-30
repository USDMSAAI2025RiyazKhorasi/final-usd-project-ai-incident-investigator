from __future__ import annotations

import json
import math
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import httpx
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sarvamai import SarvamAI
from sarvamai.core.api_error import ApiError

from agent.llm import load_dotenv

MODEL_ID = "deepseekv4.1-flash-1017"
MAX_TOKENS = 2000
PRICE_INR_PER_MILLION_INPUT_TOKENS = 14.0
PRICE_INR_PER_MILLION_OUTPUT_TOKENS = 55.0


class BudgetExceeded(RuntimeError):
    pass


class SarvamTestBudget:
    def __init__(self, path: str | Path, limit_inr: float):
        if not math.isfinite(limit_inr) or limit_inr <= 0:
            raise ValueError("SARVAM_MAX_COST_INR must be a positive finite amount")
        self.path = Path(path)
        self.limit_inr = limit_inr

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS sarvam_test_budget "
            "(id INTEGER PRIMARY KEY CHECK (id = 1), spent_inr REAL NOT NULL)"
        )
        connection.execute(
            "INSERT OR IGNORE INTO sarvam_test_budget (id, spent_inr) VALUES (1, 0)"
        )
        return connection

    def reserve(self, amount_inr: float) -> float:
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            spent = connection.execute(
                "SELECT spent_inr FROM sarvam_test_budget WHERE id = 1"
            ).fetchone()[0]
            if spent + amount_inr > self.limit_inr + 1e-12:
                connection.rollback()
                raise BudgetExceeded(
                    f"estimated spend ₹{spent + amount_inr:.4f} exceeds "
                    f"the ₹{self.limit_inr:.2f} test limit"
                )
            connection.execute(
                "UPDATE sarvam_test_budget SET spent_inr = spent_inr + ? WHERE id = 1",
                (amount_inr,),
            )
            connection.commit()
        return amount_inr

    def settle(self, reserved_inr: float, actual_inr: float) -> None:
        if not math.isfinite(actual_inr) or actual_inr < 0:
            raise ValueError("Sarvam-reported cost must be finite and non-negative")
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            spent = connection.execute(
                "SELECT spent_inr FROM sarvam_test_budget WHERE id = 1"
            ).fetchone()[0]
            connection.execute(
                "UPDATE sarvam_test_budget SET spent_inr = ? WHERE id = 1",
                (max(0.0, spent - reserved_inr + actual_inr),),
            )
            connection.commit()

    @property
    def spent_inr(self) -> float:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT spent_inr FROM sarvam_test_budget WHERE id = 1"
            ).fetchone()[0]


def estimate_cost_inr(messages: list[dict]) -> float:
    serialized = json.dumps(messages, ensure_ascii=False, default=str)
    estimated_input_tokens = max(1, len(serialized.encode("utf-8")))
    return (
        estimated_input_tokens * PRICE_INR_PER_MILLION_INPUT_TOKENS
        + MAX_TOKENS * PRICE_INR_PER_MILLION_OUTPUT_TOKENS
    ) / 1_000_000


def api_error_hint(status_code: int) -> str:
    if status_code in (401, 403):
        return "Sarvam rejected the API key. Check that the newly generated key is valid."
    if status_code == 402:
        return "The Sarvam account has no remaining API credits. Check its billing page."
    if status_code == 404:
        return "The model was not found. Sarvam model IDs are case-sensitive."
    if status_code == 429:
        return "The Sarvam rate limit or account quota was reached. Try again later."
    return f"Sarvam returned HTTP {status_code}. Check the API configuration and account."


load_dotenv()
st.set_page_config(page_title="Sarvam API Chat Test", page_icon="💬")
st.title("Sarvam API Chat Test")
st.caption("A standalone test app. It does not change the investigator's LLM provider.")

api_key = os.environ.get("SARVAM_API_KEY", "").strip()
if not api_key:
    st.error("SARVAM_API_KEY is missing. Add a newly generated key to the project root .env.")
    st.stop()

try:
    max_cost_inr = float(os.environ.get("SARVAM_MAX_COST_INR", "50"))
    budget_path = Path(
        os.environ.get("SARVAM_BUDGET_DB", "results/sarvam-test-budget.sqlite")
    )
    if not budget_path.is_absolute():
        budget_path = PROJECT_ROOT / budget_path
    budget = SarvamTestBudget(budget_path, max_cost_inr)
    client = SarvamAI(api_subscription_key=api_key)
except (OSError, RuntimeError, ValueError) as error:
    st.error(f"Could not load the Sarvam test configuration: {error}")
    st.stop()

with st.sidebar:
    st.subheader("Sarvam configuration")
    st.write(f"**Model:** `{MODEL_ID}`")
    st.write("**Input rate:** ₹14 / 1M tokens")
    st.write("**Output rate:** ₹55 / 1M tokens")
    st.metric("Test budget used", f"₹{budget.spent_inr:.4f} / ₹{budget.limit_inr:.2f}")
    st.caption("This separate INR cap does not use or change the project's USD ledger.")

st.caption(
    "A message makes a real provider request. Each request is capped at 2,000 output tokens."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Send a message to DeepSeek V4.1 Flash on Sarvam")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    request_messages = st.session_state.messages[-12:]
    reservation = None
    try:
        reservation = budget.reserve(estimate_cost_inr(request_messages))
        with st.spinner("Waiting for Sarvam..."):
            response = client.chat.completions_v2(
                model=MODEL_ID,
                messages=request_messages,
                max_tokens=MAX_TOKENS,
                reasoning_effort="none",
            )
    except BudgetExceeded as error:
        st.error(f"The Sarvam test budget blocked this request: {error}")
    except ApiError as error:
        status_code = int(getattr(error, "status_code", 0) or 0)
        if status_code < 500 and reservation is not None:
            budget.settle(reservation, 0.0)
        st.error(api_error_hint(status_code))
        if status_code:
            st.caption(f"HTTP status: {status_code}")
    except httpx.HTTPError:
        st.error("Could not reach Sarvam. Check the network and try again.")
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        st.error("Sarvam returned an unexpected response. Check the SDK and model configuration.")
    else:
        choice = response.choices[0]
        answer = choice.message.content or ""
        usage = getattr(response, "usage", None)
        if usage is not None:
            input_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
            output_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
            actual_cost_inr = (
                input_tokens * PRICE_INR_PER_MILLION_INPUT_TOKENS
                + output_tokens * PRICE_INR_PER_MILLION_OUTPUT_TOKENS
            ) / 1_000_000
            budget.settle(reservation, actual_cost_inr)

        with st.chat_message("assistant"):
            if answer:
                st.markdown(answer)
            else:
                finish_reason = getattr(choice, "finish_reason", None)
                st.warning(
                    "Sarvam returned no visible text"
                    + (f" (finish reason: {finish_reason})." if finish_reason else ".")
                )
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": answer or "Sarvam returned no visible text.",
            }
        )

if st.session_state.messages and st.button("Clear conversation"):
    st.session_state.messages = []
    st.rerun()
