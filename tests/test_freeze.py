import json

from eval import freeze


def test_freeze_binds_provider_and_model_without_credentials(tmp_path, monkeypatch):
    monkeypatch.setattr(freeze, "load_dotenv", lambda: None)
    monkeypatch.setenv("LLM_PROVIDER", "sarvam")
    monkeypatch.setenv("LLM_MODEL", "sarvam-105b")
    monkeypatch.setenv("SARVAM_API_KEY", "not-for-freeze")

    snapshots = tmp_path / "snapshots"
    manifest = snapshots / "test" / "sc-001" / "SHA256SUMS"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("test snapshot")
    out = tmp_path / "results"

    freeze.freeze(snapshots, out)

    frozen_text = (out / "freeze.json").read_text()
    frozen = json.loads(frozen_text)
    assert frozen["llm"] == {"provider": "sarvam", "model": "sarvam-105b"}
    assert "not-for-freeze" not in frozen_text
    assert freeze.check(snapshots, out) == []

    monkeypatch.setenv("LLM_MODEL", "different-model")
    assert any("LLM provider/model differs from freeze" in problem
               for problem in freeze.check(snapshots, out))
