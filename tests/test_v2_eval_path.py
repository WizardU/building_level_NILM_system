"""``predict_split`` must read the split from the manifest it is given.

A v2-trained checkpoint evaluated against the package manifest silently returns
numbers for the wrong dataset (13,013 package test windows instead of the v2
test split), which is exactly the kind of error that makes a comparison table
meaningless. These tests pin the manifest selection.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

h5py = pytest.importorskip("h5py")
torch = pytest.importorskip("torch")

from eval.evaluate import predict_split  # noqa: E402
from preprocess.config import ROOT  # noqa: E402
from train.train_one import build_model  # noqa: E402

WINDOW = 599


def _write_split(path, n: int, value: float) -> None:
    with h5py.File(path, "w") as handle:
        handle.create_dataset("x", data=np.zeros((n, WINDOW), dtype=np.float32))
        handle.create_dataset("y", data=np.full((n,), value, dtype=np.float32))


def _manifest(path, appliance: str, h5_path, stats: dict) -> None:
    path.write_text(
        json.dumps(
            {
                "dataset": path.stem,
                "window_size": WINDOW,
                "sample_period_s": 6,
                "appliances": [appliance],
                "files": {appliance: {"test": str(h5_path.relative_to(ROOT)).replace("\\", "/")}},
                "stats": {appliance: stats},
            }
        ),
        encoding="utf-8",
    )


def _checkpoint(appliance: str, stats: dict) -> dict:
    model = build_model("baseline", WINDOW)
    return {
        "appliance": appliance,
        "model_name": "baseline",
        "state_dict": model.state_dict(),
        "stats": stats,
        "window_size": WINDOW,
    }


def test_predict_split_uses_the_given_manifest(work_dir):
    appliance = "fridge"
    small = work_dir / "small_test.h5"
    large = work_dir / "large_test.h5"
    _write_split(small, 7, 0.1)
    _write_split(large, 23, 0.1)

    stats = {"agg_mean": 0.0, "agg_std": 1.0, "y_mean": 0.0, "y_std": 1.0}
    manifest_small = work_dir / "manifest_small.json"
    manifest_large = work_dir / "manifest_large.json"
    _manifest(manifest_small, appliance, small, stats)
    _manifest(manifest_large, appliance, large, stats)

    checkpoint = _checkpoint(appliance, stats)
    y_true_small, _ = predict_split(checkpoint, "test", manifest_path=manifest_small)
    y_true_large, _ = predict_split(checkpoint, "test", manifest_path=manifest_large)

    assert len(y_true_small) == 7
    assert len(y_true_large) == 23


def test_predict_split_denormalises_with_the_checkpoint_statistics(work_dir):
    appliance = "kettle"
    path = work_dir / "kettle_test.h5"
    _write_split(path, 5, 1.0)  # normalised target 1.0
    stats = {"agg_mean": 0.0, "agg_std": 1.0, "y_mean": 100.0, "y_std": 20.0}
    manifest = work_dir / "manifest.json"
    _manifest(manifest, appliance, path, stats)

    y_true, _ = predict_split(_checkpoint(appliance, stats), "test", manifest_path=manifest)
    assert np.allclose(y_true, 120.0)  # 1.0 * 20 + 100
