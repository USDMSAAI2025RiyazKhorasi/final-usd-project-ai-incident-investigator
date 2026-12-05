from types import SimpleNamespace

import pytest
from sarvamai.core.api_error import ApiError

from agent.llm import (
    BudgetExceeded,
    LLMHTTPError,
    OpenAICompatLLM,
    SarvamLLM,
    SQLiteCostBudget,
    SQLiteINRCostBudget,
    Usage,
    from_env,
)


def test_cost_budget_is_shared_across_instances_and_settled_to_actual_cost(tmp_path):
    path = tmp_path / "study.sqlite"
    first = SQLiteCostBudget(path, 0.01)
    second = SQLiteCostBudget(path, 0.01)

    reservation = first.reserve(0.007)
    with pytest.raises(BudgetExceeded, match="exceeds"):
        second.reserve(0.004)

    first.settle(reservation, 0.003)
    second.reserve(0.007)

    assert second.spent_usd == pytest.approx(0.01)


def test_cost_budget_blocks_request_before_provider_call(tmp_path, monkeypatch):
    budget = SQLiteCostBudget(tmp_path / "study.sqlite", 0.0001)
    usage = Usage(price_in=0.30, price_out=1.20, cost_budget=budget)
    llm = OpenAICompatLLM("model", "key", "https://example.test/v1", usage)
    provider_called = False

    def fake_complete(*args):
        nonlocal provider_called
        provider_called = True

    monkeypatch.setattr(llm, "_complete", fake_complete)
    with pytest.raises(BudgetExceeded, match="exceeds"):
        llm.complete("test", "system", [{"role": "user", "content": "prompt"}], max_tokens=1200)

    assert provider_called is False
    assert budget.spent_usd == 0


def test_forbidden_provider_request_releases_its_cost_reservation(tmp_path, monkeypatch):
    budget = SQLiteCostBudget(tmp_path / "study.sqlite", 0.01)
    usage = Usage(price_in=0.30, price_out=1.20, cost_budget=budget)
    llm = OpenAICompatLLM("model", "key", "https://example.test/v1", usage)

    def forbidden(*args):
        raise LLMHTTPError(403, b"upgrade required")

    monkeypatch.setattr(llm, "_complete", forbidden)

    with pytest.raises(LLMHTTPError, match="LLM HTTP 403"):
        llm.complete("test", "system", [{"role": "user", "content": "prompt"}], max_tokens=8)

    assert budget.spent_usd == 0
    assert usage.tokens == 0


def test_inr_cost_budget_is_persistent_and_settles_actual_cost(tmp_path):
    path = tmp_path / "sarvam.sqlite"
    first = SQLiteINRCostBudget(path, 0.01)
    second = SQLiteINRCostBudget(path, 0.01)

    reservation = first.reserve(0.007)
    with pytest.raises(BudgetExceeded, match="₹"):
        second.reserve(0.004)

    first.settle(reservation, 0.003)
    assert second.spent_inr == pytest.approx(0.003)


def test_sarvam_105b_uses_v2_api_and_tracks_inr_cost(tmp_path, monkeypatch):
    seen = {}
    budget = SQLiteINRCostBudget(tmp_path / "sarvam.sqlite", 1.0)
    usage = Usage(
        price_in=10,
        price_out=25,
        price_currency="INR",
        cost_budget=budget,
    )

    class FakeSarvamAI:
        def __init__(self, api_subscription_key, environment):
            seen["api_key"] = api_subscription_key
            seen["base_url"] = environment.base
            self.chat = SimpleNamespace(completions_v2=self.complete)

        def complete(self, **kwargs):
            seen["request"] = kwargs
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(message=SimpleNamespace(content="Sarvam reply"))
                ],
                usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20),
            )

    monkeypatch.setattr("sarvamai.SarvamAI", FakeSarvamAI)
    llm = SarvamLLM("sarvam-105b", "test-only", usage)
    answer = llm.complete(
        "single",
        "system prompt",
        [{"role": "user", "content": "incident"}],
        max_tokens=20,
    )

    assert answer == "Sarvam reply"
    assert seen["api_key"] == "test-only"
    assert seen["base_url"] == "https://api.sarvam.ai"
    assert seen["request"]["model"] == "sarvam-105b"
    assert seen["request"]["messages"][0] == {
        "role": "system",
        "content": "system prompt",
    }
    assert seen["request"]["max_tokens"] == 20
    assert seen["request"]["reasoning_effort"] == "none"
    assert usage.cost_inr == pytest.approx(0.0015)
    assert usage.cost_usd == 0
    assert budget.spent_inr == pytest.approx(0.0015)


def test_sarvam_forbidden_request_releases_inr_reservation(tmp_path, monkeypatch):
    budget = SQLiteINRCostBudget(tmp_path / "sarvam.sqlite", 1.0)
    usage = Usage(price_in=10, price_out=25, price_currency="INR", cost_budget=budget)

    class FakeSarvamAI:
        def __init__(self, api_subscription_key, environment):
            self.chat = SimpleNamespace(
                completions_v2=lambda **kwargs: self.reject()
            )

        def reject(self):
            raise ApiError(status_code=402, body={"code": "insufficient_quota_error"})

    monkeypatch.setattr("sarvamai.SarvamAI", FakeSarvamAI)
    llm = SarvamLLM("sarvam-105b", "test-only", usage)

    with pytest.raises(LLMHTTPError, match="LLM HTTP 402"):
        llm.complete("single", "system", [{"role": "user", "content": "incident"}])

    assert budget.spent_inr == 0
    assert usage.tokens == 0


def test_from_env_configures_sarvam_105b_with_rupee_budget(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "sarvam")
    monkeypatch.setenv("LLM_MODEL", "sarvam-105b")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.commandcode.ai/provider/v1")
    monkeypatch.setenv("SARVAM_API_KEY", "test-only")
    monkeypatch.setenv("SARVAM_BASE_URL", "https://api.sarvam.test/v1")
    monkeypatch.setenv("SARVAM_LLM_MAX_COST_INR", "10")
    monkeypatch.setenv("SARVAM_LLM_BUDGET_DB", str(tmp_path / "sarvam.sqlite"))
    monkeypatch.setenv("SARVAM_PRICE_IN_PER_MTOK_INR", "10")
    monkeypatch.setenv("SARVAM_PRICE_OUT_PER_MTOK_INR", "25")
    monkeypatch.setenv("SARVAM_LLM_TAX_RATE", "0.18")

    llm = from_env()

    assert isinstance(llm, SarvamLLM)
    assert llm.model == "sarvam-105b"
    assert llm.base_url == "https://api.sarvam.test/v1"
    assert llm.usage.price_currency == "INR"
    assert llm.usage.price_in == pytest.approx(11.8)
    assert llm.usage.price_out == pytest.approx(29.5)
    assert llm.usage.cost_budget.limit_inr == 10
    assert llm.usage.cost_budget.path == tmp_path / "sarvam.sqlite"


def test_from_env_configures_selected_provider_and_shared_budget(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "deepseek/deepseek-v4.1-flash")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.commandcode.ai/provider/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-only")
    monkeypatch.setenv("LLM_PRICE_IN_PER_MTOK", "0.30")
    monkeypatch.setenv("LLM_PRICE_OUT_PER_MTOK", "1.20")
    monkeypatch.setenv("LLM_MAX_COST_USD", "5")
    monkeypatch.setenv("LLM_BUDGET_DB", str(tmp_path / "study.sqlite"))

    llm = from_env()

    assert llm.model == "deepseek/deepseek-v4.1-flash"
    assert llm.base == "https://api.commandcode.ai/provider/v1"
    assert llm.usage.cost_budget.limit_usd == 5
    assert llm.usage.cost_budget.path == tmp_path / "study.sqlite"


def test_from_env_supports_deepseek_provider_alias(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("LLM_MODEL", "deepseek/deepseek-v4.1-flash")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.commandcode.ai/provider/v1")
    monkeypatch.setenv("LLM_API_KEY", "test-only")
    monkeypatch.setenv("LLM_PRICE_IN_PER_MTOK", "0.30")
    monkeypatch.setenv("LLM_PRICE_OUT_PER_MTOK", "1.20")
    monkeypatch.setenv("LLM_MAX_COST_USD", "5")
    monkeypatch.setenv("LLM_BUDGET_DB", str(tmp_path / "study.sqlite"))

    llm = from_env()

    assert isinstance(llm, OpenAICompatLLM)
    assert llm.name == "deepseek"
    assert llm.model == "deepseek/deepseek-v4.1-flash"
    assert llm.base == "https://api.commandcode.ai/provider/v1"
    assert llm.usage.cost_budget.limit_usd == 5
