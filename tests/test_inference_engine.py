"""Contract tests for the ONNX serving engine (``inference.engine``).

A tiny synthetic ONNX graph (window mean) pins down the normalisation contract
without shipping the 195 MB of real weights: the engine must de-normalise the
aggregate on the way in and the appliance watts on the way out.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pytest

onnx = pytest.importorskip("onnx")
pytest.importorskip("onnxruntime")

from onnx import TensorProto, helper  # noqa: E402

from inference.engine import InferenceEngine  # noqa: E402

WINDOW = 599
STATS = {"agg_mean": 100.0, "agg_std": 50.0, "y_mean": 10.0, "y_std": 2.0}


def _write_mean_model(directory, *, appliance="kettle", model_name="attention", stats=None, onnx_name=None):
    """Write a model whose output is the window mean, plus its metadata JSON."""
    stats = stats or STATS
    onnx_name = onnx_name or f"{appliance}_{model_name}.onnx"
    graph = helper.make_graph(
        [helper.make_node("ReduceMean", ["aggregate"], ["y"], axes=[1], keepdims=1)],
        "window_mean",
        [helper.make_tensor_value_info("aggregate", TensorProto.FLOAT, ["N", WINDOW])],
        [helper.make_tensor_value_info("y", TensorProto.FLOAT, ["N", 1])],
    )
    model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    model.ir_version = 8
    onnx.save(model, str(directory / onnx_name))

    meta = {
        "appliance": appliance,
        "model_name": model_name,
        "stats": stats,
        "window_size": WINDOW,
        "sample_period_s": 6,
        "on_threshold": 500.0,
        "dataset": "synthetic",
        "onnx": onnx_name,
        "metrics": {"event_f1": 0.5},
    }
    (directory / f"{appliance}_{model_name}.json").write_text(json.dumps(meta), encoding="utf-8")
    return directory


@pytest.fixture
def engine(work_dir):
    _write_mean_model(work_dir)
    return InferenceEngine(work_dir)


def test_engine_reports_the_loaded_appliance(engine):
    assert engine.appliances == ["kettle"]
    assert engine.threshold("kettle") == pytest.approx(500.0)
    assert engine.sample_period_s == 6


def test_predict_batch_denormalises_input_and_output(engine):
    # aggregate mean == agg_mean -> normalised mean 0 -> 0 * y_std + y_mean
    flat = np.full((3, WINDOW), STATS["agg_mean"], dtype=np.float32)
    np.testing.assert_allclose(engine.predict_batch("kettle", flat), [STATS["y_mean"]] * 3, rtol=0, atol=1e-4)

    # one standard deviation above the aggregate mean -> y_mean + y_std
    high = np.full((2, WINDOW), STATS["agg_mean"] + STATS["agg_std"], dtype=np.float32)
    np.testing.assert_allclose(
        engine.predict_batch("kettle", high), [STATS["y_mean"] + STATS["y_std"]] * 2, rtol=0, atol=1e-4
    )


def test_predict_batch_clips_negative_power_to_zero(work_dir):
    stats = dict(STATS, y_mean=-500.0)
    _write_mean_model(work_dir, appliance="fridge", stats=stats)
    engine = InferenceEngine(work_dir)
    out = engine.predict_batch("fridge", np.full((1, WINDOW), STATS["agg_mean"], dtype=np.float32))
    assert float(out[0]) == 0.0


def test_predict_batch_rejects_the_wrong_window_size(engine):
    with pytest.raises(ValueError):
        engine.predict_batch("kettle", np.zeros((1, WINDOW - 1), dtype=np.float32))


def test_predict_batch_rejects_an_unknown_appliance(engine):
    with pytest.raises(KeyError):
        engine.predict_batch("toaster", np.zeros((1, WINDOW), dtype=np.float32))


def test_predict_batch_accepts_a_single_window(engine):
    out = engine.predict_batch("kettle", np.full(WINDOW, STATS["agg_mean"], dtype=np.float32))
    assert out.shape == (1,)
    assert float(out[0]) == pytest.approx(STATS["y_mean"], abs=1e-4)


def test_version_is_stable_and_short(engine):
    again = InferenceEngine(engine.model_dir)
    assert engine.version == again.version
    assert len(engine.version) == 12


def test_disaggregate_series_keeps_the_input_length(engine):
    aggregate = np.full(1500, STATS["agg_mean"], dtype=np.float32)
    series = engine.disaggregate_series(aggregate)["kettle"]
    assert series.shape == aggregate.shape
    np.testing.assert_allclose(series, STATS["y_mean"], atol=1e-3)


def test_disaggregate_series_pads_a_short_series(engine):
    aggregate = np.full(100, STATS["agg_mean"], dtype=np.float32)
    series = engine.disaggregate_series(aggregate)["kettle"]
    assert series.shape == aggregate.shape
    np.testing.assert_allclose(series, STATS["y_mean"], atol=1e-3)


def test_engine_ignores_metadata_without_an_appliance(work_dir):
    _write_mean_model(work_dir)
    (work_dir / "ablation_metrics.json").write_text("[]", encoding="utf-8")
    (work_dir / "notes.json").write_text(json.dumps({"generated_at": "today"}), encoding="utf-8")
    engine = InferenceEngine(work_dir)
    assert engine.appliances == ["kettle"]


def test_engine_is_empty_when_no_model_matches(work_dir):
    meta = {
        "appliance": "kettle",
        "model_name": "attention",
        "stats": STATS,
        "window_size": WINDOW,
        "onnx": "missing.onnx",
    }
    (work_dir / "kettle_attention.json").write_text(json.dumps(meta), encoding="utf-8")
    engine = InferenceEngine(work_dir)
    assert engine.appliances == []
    # no models -> the hash of an empty blob, never a crash
    assert engine.version == hashlib.sha1(b"").hexdigest()[:12]


def test_preferred_variant_wins_when_several_are_present(work_dir):
    # baseline is lower rank than attention; the preferred one must be kept
    _write_mean_model(work_dir, model_name="baseline")
    _write_mean_model(work_dir, model_name="attention")
    engine = InferenceEngine(work_dir, preferred="attention")
    assert engine.meta["kettle"]["model_name"] == "attention"


def test_predict_point_matches_predict_batch(engine):
    window = np.full(WINDOW, STATS["agg_mean"], dtype=np.float32)
    assert engine.predict_point("kettle", window) == pytest.approx(
        float(engine.predict_batch("kettle", window)[0]), rel=1e-6
    )
