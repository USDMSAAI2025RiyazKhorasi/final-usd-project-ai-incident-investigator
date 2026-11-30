"""Provider-agnostic LLM layer with usage, cost and budget tracking.

Providers (set LLM_PROVIDER):
  anthropic  -> Anthropic Messages API           (ANTHROPIC_API_KEY or LLM_API_KEY, LLM_MODEL)
  openai     -> any OpenAI-compatible endpoint  (LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
                works with OpenAI, Azure-compatible gateways, Ollama, vLLM, LM Studio
  sarvam     -> Sarvam Chat Completions V2       (SARVAM_API_KEY, SARVAM_BASE_URL, LLM_MODEL)
  offline    -> agent/offline.py: a deterministic heuristic stand-in. It exercises the whole
                pipeline without a key. Its numbers are NOT research results.

Every agent calls `llm.complete(role, system, messages, context=...)`. Real providers
see only `system` and `messages`; `context` is the same information in structured
form, which only the offline stand-in reads.

Compatible-provider requests use the standard library; the Sarvam provider loads its SDK
only when selected.
"""
from __future__ import annotations

import json
import math
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit


class BudgetExceeded(RuntimeError):
    pass


class LLMHTTPError(RuntimeError):
    def __init__(self, status_code: int, body: bytes):
        self.status_code = status_code
        super().__init__(f"LLM HTTP {status_code}: {body[:300]!r}")


class SQLiteCostBudget:
    """A process-safe, persistent cost ceiling shared by every real-model request."""

    def __init__(self, path: str | Path, limit_usd: float):
        if not math.isfinite(limit_usd) or limit_usd <= 0:
            raise ValueError("the cost budget limit must be a positive finite amount")
        self.path = Path(path)
        self.limit_usd = limit_usd

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS llm_cost_budget "
            "(id INTEGER PRIMARY KEY CHECK (id = 1), spent_usd REAL NOT NULL)"
        )
        connection.execute("INSERT OR IGNORE INTO llm_cost_budget (id, spent_usd) VALUES (1, 0)")
        return connection

    def reserve(self, amount_usd: float) -> float:
        if not math.isfinite(amount_usd) or amount_usd < 0:
            raise ValueError("the reserved cost must be a finite non-negative amount")
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            spent = connection.execute(
                "SELECT spent_usd FROM llm_cost_budget WHERE id = 1"
            ).fetchone()[0]
            if spent + amount_usd > self.limit_usd + 1e-12:
                raise BudgetExceeded(
                    f"estimated study cost ${spent + amount_usd:.6f} exceeds "
                    f"the ${self.limit_usd:.2f} limit"
                )
            connection.execute(
                "UPDATE llm_cost_budget SET spent_usd = spent_usd + ? WHERE id = 1",
                (amount_usd,),
            )
            connection.commit()
        return amount_usd

    def settle(self, reserved_usd: float, actual_usd: float) -> None:
        if not math.isfinite(actual_usd) or actual_usd < 0:
            raise ValueError("the reported cost must be a finite non-negative amount")
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            spent = connection.execute(
                "SELECT spent_usd FROM llm_cost_budget WHERE id = 1"
            ).fetchone()[0]
            settled = spent - reserved_usd + actual_usd
            connection.execute(
                "UPDATE llm_cost_budget SET spent_usd = ? WHERE id = 1",
                (settled,),
            )
            connection.commit()
        if settled > self.limit_usd + 1e-12:
            raise BudgetExceeded(
                f"reported study cost ${settled:.6f} exceeded the ${self.limit_usd:.2f} limit"
            )

    @property
    def spent_usd(self) -> float:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT spent_usd FROM llm_cost_budget WHERE id = 1"
            ).fetchone()[0]


class SQLiteINRCostBudget:
    """A persistent rupee-denominated cost ceiling for Sarvam API requests."""

    def __init__(self, path: str | Path, limit_inr: float):
        if not math.isfinite(limit_inr) or limit_inr <= 0:
            raise ValueError("the INR budget limit must be a positive finite amount")
        self.path = Path(path)
        self.limit_inr = limit_inr

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=30, isolation_level=None)
        connection.execute(
            "CREATE TABLE IF NOT EXISTS sarvam_llm_cost_budget "
            "(id INTEGER PRIMARY KEY CHECK (id = 1), spent_inr REAL NOT NULL)"
        )
        connection.execute(
            "INSERT OR IGNORE INTO sarvam_llm_cost_budget (id, spent_inr) VALUES (1, 0)"
        )
        return connection

    def reserve(self, amount_inr: float) -> float:
        if not math.isfinite(amount_inr) or amount_inr < 0:
            raise ValueError("the reserved INR cost must be finite and non-negative")
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            spent = connection.execute(
                "SELECT spent_inr FROM sarvam_llm_cost_budget WHERE id = 1"
            ).fetchone()[0]
            if spent + amount_inr > self.limit_inr + 1e-12:
                connection.rollback()
                raise BudgetExceeded(
                    f"estimated cost ₹{spent + amount_inr:.6f} exceeds "
                    f"the ₹{self.limit_inr:.2f} limit"
                )
            connection.execute(
                "UPDATE sarvam_llm_cost_budget SET spent_inr = spent_inr + ? WHERE id = 1",
                (amount_inr,),
            )
            connection.commit()
        return amount_inr

    def settle(self, reserved_inr: float, actual_inr: float) -> None:
        if not math.isfinite(actual_inr) or actual_inr < 0:
            raise ValueError("the reported INR cost must be finite and non-negative")
        with closing(self._connect()) as connection:
            connection.execute("BEGIN IMMEDIATE")
            spent = connection.execute(
                "SELECT spent_inr FROM sarvam_llm_cost_budget WHERE id = 1"
            ).fetchone()[0]
            settled = max(0.0, spent - reserved_inr + actual_inr)
            connection.execute(
                "UPDATE sarvam_llm_cost_budget SET spent_inr = ? WHERE id = 1",
                (settled,),
            )
            connection.commit()
        if settled > self.limit_inr + 1e-12:
            raise BudgetExceeded(
                f"reported cost ₹{settled:.6f} exceeded the ₹{self.limit_inr:.2f} limit"
            )

    @property
    def spent_inr(self) -> float:
        with closing(self._connect()) as connection:
            return connection.execute(
                "SELECT spent_inr FROM sarvam_llm_cost_budget WHERE id = 1"
            ).fetchone()[0]


@dataclass
class Usage:
    """Per-investigation meter. Shared by every agent in one investigation."""
    max_tokens: int = 60000
    max_tool_calls: int = 25
    max_seconds: float = 300
    price_in: float = 0.0          # price_currency per million input tokens
    price_out: float = 0.0         # price_currency per million output tokens
    price_currency: str = "USD"
    cost_budget: SQLiteCostBudget | SQLiteINRCostBudget | None = field(default=None, repr=False)
    llm_calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    tool_calls: int = 0
    started: float = field(default_factory=time.time)
    by_role: dict = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    @property
    def tokens(self) -> int:
        return self.tokens_in + self.tokens_out

    @property
    def cost_usd(self) -> float:
        if self.price_currency != "USD":
            return 0.0
        return self.cost / 1e6

    @property
    def cost_inr(self) -> float:
        if self.price_currency != "INR":
            return 0.0
        return self.cost / 1e6

    @property
    def cost(self) -> float:
        return self.tokens_in * self.price_in + self.tokens_out * self.price_out

    @property
    def elapsed(self) -> float:
        return time.time() - self.started

    def add_llm(self, role: str, tin: int, tout: int) -> None:
        with self._lock:
            self.llm_calls += 1
            self.tokens_in += tin
            self.tokens_out += tout
            r = self.by_role.setdefault(role, {"calls": 0, "tokens": 0})
            r["calls"] += 1
            r["tokens"] += tin + tout

    def add_tool(self) -> None:
        with self._lock:
            self.tool_calls += 1

    def check(self) -> None:
        if self.tokens > self.max_tokens:
            raise BudgetExceeded(f"token budget {self.max_tokens} exceeded")
        if self.tool_calls > self.max_tool_calls:
            raise BudgetExceeded(f"tool-call budget {self.max_tool_calls} exceeded")
        if self.elapsed > self.max_seconds:
            raise BudgetExceeded(f"time budget {self.max_seconds}s exceeded")

    def as_dict(self) -> dict:
        return {"llm_calls": self.llm_calls, "tokens_in": self.tokens_in, "tokens_out": self.tokens_out,
                "tokens": self.tokens, "tool_calls": self.tool_calls, "cost_usd": round(self.cost_usd, 6),
                "cost_inr": round(self.cost_inr, 6), "cost_currency": self.price_currency,
                "latency_s": round(self.elapsed, 3), "by_role": self.by_role}


@dataclass
class LLMResponse:
    text: str
    tokens_in: int
    tokens_out: int


class LLM:
    name = "base"
    model = ""

    def __init__(self, usage: Usage | None = None):
        self.usage = usage or Usage()

    def with_usage(self, usage: Usage) -> "LLM":
        clone = object.__new__(type(self))
        clone.__dict__.update(self.__dict__)
        usage.price_in = self.usage.price_in
        usage.price_out = self.usage.price_out
        usage.price_currency = self.usage.price_currency
        usage.cost_budget = self.usage.cost_budget
        clone.usage = usage
        return clone

    def complete(self, role: str, system: str, messages: list[dict], *, temperature: float = 0.0,
                 max_tokens: int = 1200, context: dict | None = None) -> str:
        self.usage.check()
        reservation = None
        budget = self.usage.cost_budget
        if budget:
            request = json.dumps(
                [{"role": "system", "content": system}, *messages],
                ensure_ascii=False,
                default=str,
            )
            input_token_upper_bound = len(request.encode("utf-8")) + 32 * (len(messages) + 1)
            estimated_cost = (
                input_token_upper_bound * self.usage.price_in + max_tokens * self.usage.price_out
            ) / 1e6
            reservation = budget.reserve(estimated_cost)
        try:
            resp = self._complete(role, system, messages, temperature, max_tokens, context or {})
        except LLMHTTPError as error:
            if budget is not None and reservation is not None and 400 <= error.status_code < 500:
                budget.settle(reservation, 0)
            raise
        self.usage.add_llm(role, resp.tokens_in, resp.tokens_out)
        if reservation is not None:
            actual_cost = (
                resp.tokens_in * self.usage.price_in + resp.tokens_out * self.usage.price_out
            ) / 1e6
            if budget is not None and resp.tokens_in > 0:
                budget.settle(reservation, actual_cost)
        return resp.text

    def _complete(self, role, system, messages, temperature, max_tokens, context) -> LLMResponse:
        raise NotImplementedError


def _post(url: str, headers: dict, body: dict, retries: int = 4, timeout: float = 120) -> dict:
    data = json.dumps(body).encode()
    delay = 2.0
    for attempt in range(retries + 1):
        req = urllib.request.Request(
            url,
            data=data,
            headers={"content-type": "application/json", "user-agent": "ai-incident-investigator/1.0", **headers},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 529) and attempt < retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise LLMHTTPError(e.code, e.read(300)) from e
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(delay)
                delay *= 2
                continue
            raise
    raise RuntimeError("unreachable")


class AnthropicLLM(LLM):
    name = "anthropic"

    def __init__(self, model: str, api_key: str, usage: Usage | None = None,
                 base_url: str = "https://api.anthropic.com"):
        super().__init__(usage)
        self.model, self.key, self.base = model, api_key, base_url.rstrip("/")

    def _complete(self, role, system, messages, temperature, max_tokens, context):
        out = _post(f"{self.base}/v1/messages",
                    {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
                    {"model": self.model, "system": system, "messages": messages,
                     "temperature": temperature, "max_tokens": max_tokens})
        text = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
        u = out.get("usage", {})
        return LLMResponse(text, u.get("input_tokens", 0), u.get("output_tokens", 0))


class OpenAICompatLLM(LLM):
    name = "openai"

    def __init__(self, model: str, api_key: str, base_url: str, usage: Usage | None = None):
        super().__init__(usage)
        self.model, self.key, self.base = model, api_key, base_url.rstrip("/")

    def _complete(self, role, system, messages, temperature, max_tokens, context):
        headers = {"authorization": f"Bearer {self.key}"} if self.key else {}
        out = _post(f"{self.base}/chat/completions", headers,
                    {"model": self.model, "messages": [{"role": "system", "content": system}, *messages],
                     "temperature": temperature, "max_tokens": max_tokens})
        text = out["choices"][0]["message"].get("content") or ""
        u = out.get("usage", {})
        return LLMResponse(text, u.get("prompt_tokens", 0), u.get("completion_tokens", 0))


class SarvamLLM(LLM):
    name = "sarvam"

    def __init__(
        self,
        model: str,
        api_key: str,
        usage: Usage | None = None,
        *,
        base_url: str = "https://api.sarvam.ai",
    ):
        super().__init__(usage)
        try:
            from sarvamai import SarvamAI
            from sarvamai.environment import SarvamAIEnvironment
        except ImportError as error:
            raise RuntimeError("install the sarvamai package to use the Sarvam provider") from error

        base_url = base_url.strip().rstrip("/")
        try:
            parsed_base_url = urlsplit(base_url)
        except ValueError as error:
            raise RuntimeError("SARVAM_BASE_URL must be an absolute HTTP(S) URL") from error
        if (parsed_base_url.scheme not in ("http", "https") or not parsed_base_url.netloc
                or parsed_base_url.query or parsed_base_url.fragment):
            raise RuntimeError("SARVAM_BASE_URL must be an absolute HTTP(S) URL without query or fragment")

        sdk_environment = SarvamAIEnvironment.PRODUCTION
        if base_url != sdk_environment.base:
            sdk_environment = SarvamAIEnvironment(
                base=base_url,
                creative=sdk_environment.creative,
                production=sdk_environment.production,
            )
        self.model = model
        self.base_url = base_url
        self.client = SarvamAI(environment=sdk_environment, api_subscription_key=api_key)

    def _complete(self, role, system, messages, temperature, max_tokens, context):
        from sarvamai.core.api_error import ApiError

        try:
            response = self.client.chat.completions_v2(
                model=self.model,
                messages=[{"role": "system", "content": system}, *messages],
                temperature=temperature,
                max_tokens=max_tokens,
                reasoning_effort="none",
            )
        except ApiError as error:
            body = json.dumps(error.body, ensure_ascii=False, default=str).encode("utf-8")
            raise LLMHTTPError(error.status_code or 0, body) from error

        text = response.choices[0].message.content or ""
        response_usage = response.usage
        return LLMResponse(
            text,
            int(getattr(response_usage, "prompt_tokens", 0) or 0),
            int(getattr(response_usage, "completion_tokens", 0) or 0),
        )


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def load_dotenv(path: Path | None = None) -> None:
    """Read KEY=VALUE lines from the repo's .env into os.environ (existing variables win)."""
    path = path or Path(__file__).resolve().parents[1] / ".env"
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def from_env(usage: Usage | None = None) -> LLM:
    load_dotenv()
    provider = os.environ.get("LLM_PROVIDER", "offline").lower()
    model = os.environ.get("LLM_MODEL", "")
    usage = usage or Usage()
    if provider == "sarvam":
        key = os.environ.get("SARVAM_API_KEY", "")
        if not key or not model:
            raise RuntimeError("set SARVAM_API_KEY and LLM_MODEL for the sarvam provider")
        base_url = os.environ.get("SARVAM_BASE_URL", "https://api.sarvam.ai")
        price_in = float(os.environ.get("SARVAM_PRICE_IN_PER_MTOK_INR", "10"))
        price_out = float(os.environ.get("SARVAM_PRICE_OUT_PER_MTOK_INR", "25"))
        tax_rate = float(os.environ.get("SARVAM_LLM_TAX_RATE", "0.18"))
        if not math.isfinite(tax_rate) or tax_rate < 0:
            raise RuntimeError("SARVAM_LLM_TAX_RATE must be a finite non-negative fraction")
        if (not math.isfinite(price_in) or not math.isfinite(price_out)
                or price_in <= 0 or price_out <= 0):
            raise RuntimeError("Sarvam input and output prices must be positive finite INR rates")
        usage.price_in = price_in * (1 + tax_rate)
        usage.price_out = price_out * (1 + tax_rate)
        usage.price_currency = "INR"
        budget_limit = float(os.environ.get("SARVAM_LLM_MAX_COST_INR", "10"))
        budget_path = Path(
            os.environ.get("SARVAM_LLM_BUDGET_DB", "results/sarvam-project-budget.sqlite")
        )
        if not budget_path.is_absolute():
            budget_path = Path(__file__).resolve().parents[1] / budget_path
        usage.cost_budget = SQLiteINRCostBudget(budget_path, budget_limit)
        return SarvamLLM(model, key, usage, base_url=base_url)

    usage.price_currency = "USD"
    usage.price_in = float(os.environ.get("LLM_PRICE_IN_PER_MTOK", usage.price_in or 0))
    usage.price_out = float(os.environ.get("LLM_PRICE_OUT_PER_MTOK", usage.price_out or 0))
    max_cost = float(os.environ.get("LLM_MAX_COST_USD", "5"))
    if not math.isfinite(max_cost) or max_cost < 0:
        raise ValueError("LLM_MAX_COST_USD must be a finite non-negative amount")
    if provider in ("anthropic", "openai", "deepseek") and max_cost > 0:
        if (not math.isfinite(usage.price_in) or not math.isfinite(usage.price_out)
                or usage.price_in <= 0 or usage.price_out <= 0):
            raise RuntimeError("set positive LLM_PRICE_IN_PER_MTOK and LLM_PRICE_OUT_PER_MTOK for the cost cap")
        budget_path = Path(os.environ.get("LLM_BUDGET_DB", "results/model-budget.sqlite"))
        if not budget_path.is_absolute():
            budget_path = Path(__file__).resolve().parents[1] / budget_path
        usage.cost_budget = SQLiteCostBudget(budget_path, max_cost)
    if provider == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("LLM_API_KEY", "")
        if not key or not model:
            raise RuntimeError("set ANTHROPIC_API_KEY (or LLM_API_KEY) and LLM_MODEL for the anthropic provider")
        return AnthropicLLM(model, key, usage)
    if provider in ("openai", "deepseek"):
        if not model:
            raise RuntimeError(f"set LLM_MODEL for the {provider} provider")
        key = os.environ.get("LLM_API_KEY", "")
        if provider == "deepseek" and not key:
            raise RuntimeError("set LLM_API_KEY for the deepseek provider")
        default_base = "https://api.deepseek.com" if provider == "deepseek" else "https://api.openai.com/v1"
        llm = OpenAICompatLLM(model, key, os.environ.get("LLM_BASE_URL", default_base), usage)
        if provider == "deepseek":
            llm.name = "deepseek"
        return llm
    if provider == "offline":
        from agent.offline import OfflineLLM
        return OfflineLLM(usage)
    raise RuntimeError(f"unknown LLM_PROVIDER {provider}")


# ------------------------------------------------------------------ JSON helpers
_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def parse_json(text: str):
    """Extract the first JSON object or array from model output (tolerates prose and code fences)."""
    dec = json.JSONDecoder()
    m = _FENCE.search(text)
    for chunk in ([m.group(1)] if m else []) + [text]:
        for i, ch in enumerate(chunk):
            if ch in "{[":
                try:
                    obj, _ = dec.raw_decode(chunk, i)
                    return obj
                except json.JSONDecodeError:
                    continue
    raise ValueError(f"no JSON found in model output: {text[:200]!r}")
