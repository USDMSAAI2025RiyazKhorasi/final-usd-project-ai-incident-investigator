from pathlib import Path
from types import SimpleNamespace

from sarvamai.core.api_error import ApiError
from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "API_LLM Test" / "chatbot.py"


def configure_sarvam(monkeypatch, tmp_path, max_cost="50"):
    monkeypatch.setenv("SARVAM_API_KEY", "test-only-key")
    monkeypatch.setenv("SARVAM_MAX_COST_INR", max_cost)
    monkeypatch.setenv("SARVAM_BUDGET_DB", str(tmp_path / "sarvam-test.sqlite"))


def test_sarvam_chat_calls_model_only_after_message(monkeypatch, tmp_path):
    configure_sarvam(monkeypatch, tmp_path)
    calls = []

    class FakeSarvamAI:
        def __init__(self, api_subscription_key):
            assert api_subscription_key == "test-only-key"
            self.chat = SimpleNamespace(completions_v2=self.complete)

        def complete(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Sarvam test response")
                    )
                ],
                usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
            )

    monkeypatch.setattr("sarvamai.SarvamAI", FakeSarvamAI)
    app = AppTest.from_file(str(APP_PATH)).run()

    assert not app.exception
    assert calls == []
    assert any("₹50.00" in item.value for item in app.metric)

    app.chat_input[0].set_value("Are you working?").run()

    assert not app.exception
    assert len(calls) == 1
    assert calls[0]["model"] == "deepseekv4.1-flash-1017"
    assert calls[0]["max_tokens"] == 2000
    assert calls[0]["reasoning_effort"] == "none"
    assert calls[0]["messages"][-1] == {
        "role": "user",
        "content": "Are you working?",
    }
    assert "Sarvam test response" in [item.value for item in app.markdown]


def test_sarvam_budget_blocks_request_before_api_call(monkeypatch, tmp_path):
    configure_sarvam(monkeypatch, tmp_path, max_cost="0.00001")
    calls = []

    class FakeSarvamAI:
        def __init__(self, api_subscription_key):
            self.chat = SimpleNamespace(completions_v2=lambda **kwargs: calls.append(kwargs))

    monkeypatch.setattr("sarvamai.SarvamAI", FakeSarvamAI)
    app = AppTest.from_file(str(APP_PATH)).run()
    app.chat_input[0].set_value("Test budget").run()

    assert not app.exception
    assert calls == []
    assert any("budget blocked" in item.value.lower() for item in app.error)


def test_sarvam_credit_error_is_clear_and_releases_reservation(monkeypatch, tmp_path):
    configure_sarvam(monkeypatch, tmp_path)

    def reject_request(**kwargs):
        raise ApiError(status_code=402, body={"code": "insufficient_quota_error"})

    class FakeSarvamAI:
        def __init__(self, api_subscription_key):
            self.chat = SimpleNamespace(completions_v2=reject_request)

    monkeypatch.setattr("sarvamai.SarvamAI", FakeSarvamAI)
    app = AppTest.from_file(str(APP_PATH)).run()
    app.chat_input[0].set_value("Check credits").run()

    assert not app.exception
    assert any("no remaining API credits" in item.value for item in app.error)
    assert any("₹0.0000 / ₹50.00" in item.value for item in app.metric)


def test_empty_sarvam_completion_reports_finish_reason(monkeypatch, tmp_path):
    configure_sarvam(monkeypatch, tmp_path)

    class FakeSarvamAI:
        def __init__(self, api_subscription_key):
            self.chat = SimpleNamespace(
                completions_v2=lambda **kwargs: SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(content=""),
                            finish_reason="length",
                        )
                    ],
                    usage=SimpleNamespace(prompt_tokens=5, completion_tokens=2000),
                )
            )

    monkeypatch.setattr("sarvamai.SarvamAI", FakeSarvamAI)
    app = AppTest.from_file(str(APP_PATH)).run()
    app.chat_input[0].set_value("Check empty response").run()

    assert not app.exception
    assert any("finish reason: length" in item.value for item in app.warning)
