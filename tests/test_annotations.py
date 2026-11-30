import json
from pathlib import Path

import pytest

from eval.annotations import (
    agreement,
    cohen_kappa,
    load_items,
    load_labels,
    prepare_items,
    save_label,
)


def _write_case(folder: Path, run: int, suffix: str) -> None:
    folder = folder / f"r{run}"
    raw = folder / "raw.json"
    raw.parent.mkdir(parents=True)
    raw.write_text(json.dumps({"observation": suffix}), encoding="utf-8")
    evidence = [{
        "id": f"e{run}",
        "hypothesis_id": "h1",
        "claimed": "supports",
        "summary": f"metric says {suffix}",
        "verdict": "SUPPORTS",
        "verdict_reason": "the metric aligns",
        "provenance": {"raw_ref": str(raw), "raw_hash": suffix, "tool": "query_metrics"},
    }]
    (folder / "evidence.json").write_text(json.dumps(evidence), encoding="utf-8")
    (folder / "hypotheses.json").write_text(
        json.dumps([{"id": "h1", "service": "orders", "cause_type": "resource_exhaustion",
                    "description": "pool saturation"}]),
        encoding="utf-8",
    )


def test_annotation_sample_is_stable_deduplicated_and_blind(tmp_path):
    run_dir = tmp_path / "runs"
    _write_case(run_dir / "sc-001", 1, "raw-a")
    _write_case(run_dir / "sc-001", 2, "raw-a")
    _write_case(run_dir / "sc-002", 1, "raw-b")

    items = prepare_items(run_dir, tmp_path / "annotations", count=2, seed=590)

    assert len(items) == 2
    assert items == prepare_items(run_dir, tmp_path / "annotations", count=99, seed=42)
    assert all("ground_truth" not in json.dumps(item).lower() for item in items)
    assert all("verifier_label" not in item and "verifier_reason" not in item for item in items)
    assert (tmp_path / "annotations" / "verifier-key.jsonl").is_file()
    assert all(item["hypothesis"]["service"] == "orders" for item in items)


def test_labels_are_separate_and_agreement_is_computed(tmp_path):
    run_dir = tmp_path / "runs"
    _write_case(run_dir / "sc-001", 1, "raw-a")
    _write_case(run_dir / "sc-002", 1, "raw-b")
    out_dir = tmp_path / "annotations"
    items = prepare_items(run_dir, out_dir, count=2)

    save_label(items[0]["id"], "annotator-a", "SUPPORTS", "aligned evidence", out_dir)
    save_label(items[0]["id"], "annotator-b", "SUPPORTS", "", out_dir)
    save_label(items[1]["id"], "annotator-a", "IRRELEVANT", "", out_dir)
    save_label(items[1]["id"], "annotator-b", "CONTRADICTS", "", out_dir)

    assert len(load_items(out_dir)) == 2
    assert len(load_labels("annotator-a", out_dir)) == 2
    assert len(load_labels("annotator-b", out_dir)) == 2
    summary = agreement(out_dir)
    assert summary["paired"] == 2
    assert summary["cohen_kappa"] == pytest.approx(1 / 3)
    assert summary["verifier_comparable_items"] == 2


def test_annotation_inputs_are_validated(tmp_path):
    run_dir = tmp_path / "runs"
    _write_case(run_dir / "sc-001", 1, "raw-a")
    out_dir = tmp_path / "annotations"
    item = prepare_items(run_dir, out_dir, count=1)[0]

    with pytest.raises(ValueError, match="label must be"):
        save_label(item["id"], "annotator-a", "WRONG", out_dir=out_dir)
    with pytest.raises(ValueError, match="annotator must be"):
        save_label(item["id"], "annotator-c", "SUPPORTS", out_dir=out_dir)


def test_kappa_handles_empty_and_perfect_agreement():
    assert cohen_kappa([], []) is None
    assert cohen_kappa(["SUPPORTS", "IRRELEVANT"], ["SUPPORTS", "IRRELEVANT"]) == 1.0


def test_existing_annotation_set_migrates_verifier_key_without_losing_labels(tmp_path):
    out_dir = tmp_path / "annotations"
    out_dir.mkdir()
    existing_item = {"id": "item-1", "summary": "raw evidence", "verifier_label": "SUPPORTS",
                     "verifier_reason": "matches"}
    (out_dir / "items.jsonl").write_text(json.dumps(existing_item) + "\n", encoding="utf-8")
    (out_dir / "labels").mkdir()
    existing_label = {"item_id": "item-1", "annotator": "annotator-b", "label": "IRRELEVANT"}
    (out_dir / "labels" / "annotator-b.jsonl").write_text(json.dumps(existing_label) + "\n", encoding="utf-8")

    items = prepare_items(tmp_path / "not-needed", out_dir)

    assert items == [{"id": "item-1", "summary": "raw evidence"}]
    assert load_labels("annotator-b", out_dir)["item-1"]["label"] == "IRRELEVANT"
    key = json.loads((out_dir / "verifier-key.jsonl").read_text(encoding="utf-8"))
    assert key["label"] == "SUPPORTS"
