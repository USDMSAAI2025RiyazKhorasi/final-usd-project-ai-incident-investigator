"""Prepare a blind dev evidence set and collect independent human labels."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LABELS = ("SUPPORTS", "CONTRADICTS", "IRRELEVANT", "INSUFFICIENT")
ANNOTATORS = ("annotator-a", "annotator-b")
DEFAULT_RUN = Path("results/runs/C2-dev")
DEFAULT_OUT = Path("results/annotations")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_jsonl_atomic(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
        raise


def _candidate_items(run_dir: Path) -> list[dict]:
    candidates: dict[tuple[str, str, str], dict] = {}
    for evidence_path in sorted(run_dir.glob("sc-*/r*/evidence.json")):
        scenario = evidence_path.parents[1].name
        run = evidence_path.parent.name
        hypotheses_path = evidence_path.with_name("hypotheses.json")
        hypotheses = {h["id"]: h for h in _read_json(hypotheses_path)} if hypotheses_path.exists() else {}
        for evidence in _read_json(evidence_path):
            provenance = evidence.get("provenance") or {}
            raw_ref = provenance.get("raw_ref")
            if not raw_ref:
                continue
            raw_path = Path(raw_ref)
            if not raw_path.is_file():
                continue
            raw_text = raw_path.read_text(encoding="utf-8")
            try:
                raw_excerpt = json.dumps(json.loads(raw_text), ensure_ascii=False, indent=2)
            except json.JSONDecodeError:
                raw_excerpt = raw_text
            hypothesis = hypotheses.get(evidence.get("hypothesis_id"), {})
            stable_key = (
                scenario,
                str(evidence.get("summary", "")),
                str(provenance.get("raw_hash", "")),
            )
            item_id = hashlib.sha256("\0".join(stable_key).encode("utf-8")).hexdigest()[:16]
            candidates.setdefault(stable_key, {
                "id": item_id,
                "scenario": scenario,
                "run": run,
                "evidence_id": evidence.get("id", ""),
                "hypothesis": {
                    "service": hypothesis.get("service", ""),
                    "cause_type": hypothesis.get("cause_type", ""),
                    "description": hypothesis.get("description", ""),
                },
                "claimed": evidence.get("claimed", ""),
                "summary": evidence.get("summary", ""),
                "tool": provenance.get("tool", ""),
                "raw_excerpt": raw_excerpt[:12000],
                "verifier_label": evidence.get("verdict"),
                "verifier_reason": evidence.get("verdict_reason"),
            })
    return list(candidates.values())


def prepare_items(run_dir: Path = DEFAULT_RUN, out_dir: Path = DEFAULT_OUT, count: int = 150,
                  seed: int = 590, force: bool = False) -> list[dict]:
    """Create a stable, ground-truth-blind sample; never replace it implicitly."""
    items_path = out_dir / "items.jsonl"
    if items_path.exists() and not force:
        existing = [json.loads(line) for line in items_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        leaked_labels = []
        for item in existing:
            if "verifier_label" in item or "verifier_reason" in item:
                leaked_labels.append({
                    "item_id": item["id"],
                    "label": item.pop("verifier_label", None),
                    "reason": item.pop("verifier_reason", None),
                })
        if leaked_labels:
            _write_jsonl_atomic(out_dir / "verifier-key.jsonl", leaked_labels)
            _write_jsonl_atomic(items_path, existing)
        return existing
    candidates = _candidate_items(run_dir)
    if len(candidates) < count:
        raise ValueError(f"Need {count} unique evidence items; found {len(candidates)} in {run_dir}")
    selected = random.Random(seed).sample(sorted(candidates, key=lambda row: row["id"]), count)
    selected.sort(key=lambda row: row["id"])
    verifier_key = []
    for item in selected:
        verifier_key.append({
            "item_id": item["id"],
            "label": item.pop("verifier_label", None),
            "reason": item.pop("verifier_reason", None),
        })
    _write_jsonl_atomic(out_dir / "verifier-key.jsonl", verifier_key)
    _write_jsonl_atomic(items_path, selected)
    return selected


def load_items(out_dir: Path = DEFAULT_OUT) -> list[dict]:
    path = out_dir / "items.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_labels(annotator: str, out_dir: Path = DEFAULT_OUT) -> dict[str, dict]:
    if annotator not in ANNOTATORS:
        raise ValueError(f"annotator must be one of {', '.join(ANNOTATORS)}")
    path = out_dir / "labels" / f"{annotator}.jsonl"
    if not path.exists():
        return {}
    return {
        row["item_id"]: row
        for row in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())
    }


def save_label(item_id: str, annotator: str, label: str, reason: str = "",
               out_dir: Path = DEFAULT_OUT) -> dict:
    if annotator not in ANNOTATORS:
        raise ValueError(f"annotator must be one of {', '.join(ANNOTATORS)}")
    if label not in LABELS:
        raise ValueError(f"label must be one of {', '.join(LABELS)}")
    if item_id not in {item["id"] for item in load_items(out_dir)}:
        raise ValueError(f"unknown annotation item: {item_id}")
    path = out_dir / "labels" / f"{annotator}.jsonl"
    rows = [row for row in load_labels(annotator, out_dir).values() if row["item_id"] != item_id]
    saved = {
        "item_id": item_id,
        "annotator": annotator,
        "label": label,
        "reason": reason.strip()[:1000],
        "labeled_at": datetime.now(timezone.utc).isoformat(),
    }
    rows.append(saved)
    rows.sort(key=lambda row: row["item_id"])
    _write_jsonl_atomic(path, rows)
    return saved


def cohen_kappa(left: list[str], right: list[str]) -> float | None:
    if len(left) != len(right) or not left:
        return None
    labels = sorted(set(left) | set(right))
    observed = sum(a == b for a, b in zip(left, right)) / len(left)
    left_counts = {label: left.count(label) for label in labels}
    right_counts = {label: right.count(label) for label in labels}
    expected = sum(left_counts[label] * right_counts[label] for label in labels) / len(left) ** 2
    if expected == 1:
        return 1.0 if observed == 1 else None
    return (observed - expected) / (1 - expected)


def agreement(out_dir: Path = DEFAULT_OUT) -> dict:
    items = {item["id"]: item for item in load_items(out_dir)}
    verifier_path = out_dir / "verifier-key.jsonl"
    verifier_labels = {}
    if verifier_path.exists():
        verifier_labels = {
            row["item_id"]: row.get("label")
            for row in (json.loads(line) for line in verifier_path.read_text(encoding="utf-8").splitlines()
                        if line.strip())
        }
    labels_a = load_labels("annotator-a", out_dir)
    labels_b = load_labels("annotator-b", out_dir)
    common = sorted(set(labels_a) & set(labels_b) & set(items))
    human_a = [labels_a[item_id]["label"] for item_id in common]
    human_b = [labels_b[item_id]["label"] for item_id in common]
    verifier = [verifier_labels.get(item_id) for item_id in common]
    valid = [(a, b, v) for a, b, v in zip(human_a, human_b, verifier) if v in LABELS]
    return {
        "items": len(items),
        "annotator_a_completed": len(set(labels_a) & set(items)),
        "annotator_b_completed": len(set(labels_b) & set(items)),
        "paired": len(common),
        "cohen_kappa": cohen_kappa(human_a, human_b),
        "verifier_vs_annotator_a": cohen_kappa(
            [labels_a[item_id]["label"] for item_id in common if verifier_labels.get(item_id) in LABELS],
            [verifier_labels[item_id] for item_id in common if verifier_labels.get(item_id) in LABELS],
        ),
        "verifier_vs_annotator_b": cohen_kappa(
            [labels_b[item_id]["label"] for item_id in common if verifier_labels.get(item_id) in LABELS],
            [verifier_labels[item_id] for item_id in common if verifier_labels.get(item_id) in LABELS],
        ),
        "verifier_comparable_items": len(valid),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--count", type=int, default=150)
    parser.add_argument("--seed", type=int, default=590)
    parser.add_argument("--force", action="store_true", help="replace the item set; existing labels are retained")
    args = parser.parse_args()
    items = prepare_items(args.run_dir, args.out_dir, args.count, args.seed, args.force)
    print(json.dumps({"prepared": len(items), "out_dir": str(args.out_dir)}, indent=2))


if __name__ == "__main__":
    main()
