"""The manifest must decide which ONNX serves which appliance (P1-5).

A manifest-driven engine is what makes per-appliance routing real: the fridge is
served by the baseline while the other appliances use attention. The synthetic
models here differ only in their output constant, so a wrong routing is
immediately visible.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

onnx = pytest.importorskip("onnx")
pytest.importorskip("onnxruntime")

from onnx import TensorProto, helper  # noqa: E402

from inference.engine import InferenceEngine  # noqa: E402

WINDOW = 599


def _write_mean_model(path, *, offset: float):
    graph = helper.make_graph(
        [
            helper.make_node("ReduceMean", ["aggregate"], ["mean"], axes=[1], keepdims=1),
            helper.make_node("Add", ["mean", "offset"], ["y"]),
        ],
        f"mean_plus_{offset}",
        [helper.make_tensor_value_info("aggregate", TensorProto.FLOAT, ["N", WINDOW])],
        [helper.make_tensor_value_info("y", TensorProto.FLOAT, ["N", 1])],
        [helper.make_tensor("offset", TensorProto.FLOAT, [1], [offset])],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    model.ir_version = 8
    onnx.save(model, str(path))


def _entry(onnx_name: str, *, y_mean: float, model_name: str, seed: int) -> dict:
    return {
        "model_name": model_name,
        "seed": seed,
        "onnx": onnx_name,
        # y_std = 1 and y_mean = 0 so the watt output equals the model's output
        "stats": {"agg_mean": 100.0, "agg_std": 50.0, "y_mean": y_mean, "y_std": 1.0},
        "window_size": WINDOW,
        "sample_period_s": 6,
        "on_threshold": 50.0,
        "dataset": "synthetic",
    }


def _write_manifest(directory, appliances: dict) -> None:
    (directory / "model_manifest.json").write_text(
        json.dumps({"protocol": {"routing": "per appliance"}, "appliances": appliances}),
        encoding="utf-8",
    )


def test_manifest_routes_each_appliance_to_its_own_model(work_dir):
    _write_mean_model(work_dir / "attention.onnx", offset=10.0)
    _write_mean_model(work_dir / "baseline.onnx", offset=20.0)
    _write_manifest(
        work_dir,
        {
            "kettle": _entry("attention.onnx", y_mean=0.0, model_name="attention", seed=42),
            "fridge": _entry("baseline.onnx", y_mean=0.0, model_name="baseline", seed=7),
            "dishwasher": _entry("attention.onnx", y_mean=0.0, model_name="attention", seed=7),
        },
    )
    engine = InferenceEngine(work_dir)
    assert engine.appliances == ["dishwasher", "fridge", "kettle"]
    assert engine.meta["fridge"]["model_name"] == "baseline"
    assert engine.meta["kettle"]["model_name"] == "attention"
    assert engine.meta["fridge"]["seed"] == 7
    assert engine.manifest is not None

    x = np.full((1, WINDOW), 100.0, dtype=np.float32)  # == agg_mean -> normalised 0
    assert float(engine.predict_batch("fridge", x)[0]) == pytest.approx(20.0, abs=1e-4)
    assert float(engine.predict_batch("kettle", x)[0]) == pytest.approx(10.0, abs=1e-4)


def test_manifest_skips_appliances_whose_onnx_is_missing(work_dir):
    _write_mean_model(work_dir / "attention.onnx", offset=10.0)
    _write_manifest(
        work_dir,
        {
            "kettle": _entry("attention.onnx", y_mean=0.0, model_name="attention", seed=42),
            "fridge": _entry("missing.onnx", y_mean=0.0, model_name="baseline", seed=42),
        },
    )
    engine = InferenceEngine(work_dir)
    assert engine.appliances == ["kettle"]


def test_without_a_manifest_the_legacy_scan_is_used(work_dir):
    _write_mean_model(work_dir / "attention.onnx", offset=10.0)
    legacy = {
        "appliance": "kettle",
        "model_name": "attention",
        "stats": {"agg_mean": 100.0, "agg_std": 50.0, "y_mean": 0.0, "y_std": 2.0},
        "window_size": WINDOW,
        "sample_period_s": 6,
        "on_threshold": 50.0,
        "onnx": "attention.onnx",
    }
    (work_dir / "kettle_attention.json").write_text(json.dumps(legacy), encoding="utf-8")
    engine = InferenceEngine(work_dir)
    assert engine.appliances == ["kettle"]
    assert engine.manifest is None


def test_manifest_threshold_is_used_for_serving(work_dir):
    _write_mean_model(work_dir / "attention.onnx", offset=10.0)
    entry = _entry("attention.onnx", y_mean=0.0, model_name="attention", seed=42)
    entry["on_threshold"] = 123.0
    _write_manifest(work_dir, {"kettle": entry})
    engine = InferenceEngine(work_dir)
    assert engine.threshold("kettle") == pytest.approx(123.0)
