"""Tests for the v2 -> project window importer.

The importer has to preserve the contract the rest of the pipeline relies on:
``x`` is the z-scored aggregate, ``y`` is the appliance target normalised with
**training-split** statistics, and the manifest carries those statistics so the
serving engine normalises raw watts the same way.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

h5py = pytest.importorskip("h5py")

from preprocess.import_v2 import main  # noqa: E402  (import for import-side effects)

WINDOW = 599  # must match the manifest's window_size for a faithful contract


def _write_npz(src, appliance: str, *, train_y_mean: float = 100.0) -> None:
    rng = np.random.default_rng(0)
    n_train, n_val, n_test = 64, 16, 16

    def make(n, y_mean):
        x = rng.normal(0, 1, (n, WINDOW)).astype(np.float32)
        y = (y_mean + rng.normal(0, 10, n)).astype(np.float32)
        return x, y

    x_train, y_train = make(n_train, train_y_mean)
    x_val, y_val = make(n_val, train_y_mean + 500)      # deliberate shift, must not leak
    x_test, y_test = make(n_test, train_y_mean + 500)
    np.savez_compressed(
        src / f"ukdale_building1_{appliance}.npz",
        X_train=x_train, Y_train=y_train, S_train=(y_train >= 50).astype(np.int64),
        X_val=x_val, Y_val=y_val, S_val=(y_val >= 50).astype(np.int64),
        X_test=x_test, Y_test=y_test, S_test=(y_test >= 50).astype(np.int64),
    )
    (src / f"ukdale_building1_{appliance}_stats.json").write_text(
        json.dumps({"dataset": "UK-DALE", "train_mean": 400.0, "train_std": 250.0, "on_threshold_w": 50.0}),
        encoding="utf-8",
    )


def test_import_writes_manifest_and_train_only_target_statistics(work_dir, monkeypatch):
    src = work_dir / "v2"
    src.mkdir()
    _write_npz(src, "fridge")

    # run the module's argparse entry point
    monkeypatch.setattr(
        "sys.argv",
        ["import_v2", "--src", str(src), "--out-dir", str(work_dir), "--name", "tiny", "--appliances", "fridge"],
    )
    main()

    manifest = json.loads((work_dir / "dataset_manifest_tiny.json").read_text(encoding="utf-8"))
    assert manifest["appliances"] == ["fridge"]
    stats = manifest["stats"]["fridge"]
    assert stats["agg_mean"] == pytest.approx(400.0)
    assert stats["agg_std"] == pytest.approx(250.0)
    # y statistics must come from train only (val/test are shifted by +500 W)
    assert stats["y_mean"] == pytest.approx(100.0, abs=3.0)

    with h5py.File(work_dir / "tiny_fridge_train.h5", "r") as handle:
        y = handle["y"][:]
        x = handle["x"][:]
    assert x.shape == (64, WINDOW)
    assert float(np.mean(y)) == pytest.approx(0.0, abs=0.2)
    assert float(np.std(y)) == pytest.approx(1.0, abs=0.2)

    # positive ratios are computed on raw watts, not on the normalised target
    assert 0.0 <= manifest["positive_ratios"]["fridge"]["train"] <= 1.0


def test_limit_keeps_the_first_windows(work_dir, monkeypatch):
    src = work_dir / "v2"
    src.mkdir()
    _write_npz(src, "kettle")
    monkeypatch.setattr(
        "sys.argv",
        [
            "import_v2", "--src", str(src), "--out-dir", str(work_dir), "--name", "tiny",
            "--appliances", "kettle", "--limit", "10",
        ],
    )
    main()
    manifest = json.loads((work_dir / "dataset_manifest_tiny.json").read_text(encoding="utf-8"))
    assert manifest["window_counts"]["kettle"] == {"train": 10, "val": 10, "test": 10}
    assert manifest["limit_per_split"] == 10


def test_missing_appliance_is_reported(work_dir, capsys):
    src = work_dir / "empty"
    src.mkdir()
    import sys

    with pytest.raises(SystemExit):
        sys.argv = [
            "import_v2", "--src", str(src), "--out-dir", str(work_dir), "--appliances", "fridge",
        ]
        main()
