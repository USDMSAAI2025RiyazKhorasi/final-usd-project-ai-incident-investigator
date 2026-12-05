from pathlib import Path

from eval.run import ROOT, snapshot_reference


def test_snapshot_reference_is_relative_for_workspace_snapshots(tmp_path):
    assert snapshot_reference(ROOT / "snapshots") == "snapshots"
    assert snapshot_reference(tmp_path / "external snapshots") == str(
        (tmp_path / "external snapshots").resolve()
    )
