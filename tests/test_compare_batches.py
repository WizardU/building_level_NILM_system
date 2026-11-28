"""The batch comparison must not invent a verdict.

The v2 decision ("invest GPU hours" vs "pivot to model work") is read off the
mean per-appliance reduction, so the macro maths and the thresholds are pinned
here with synthetic batches.
"""

from __future__ import annotations

import json

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("preprocess.config")

from eval.compare_batches import BAD, GOOD, load_batch, macro, summarise  # noqa: E402


def _write_batch(path, rows) -> None:
    path.write_text(json.dumps(rows), encoding="utf-8")


def _rows(appliance: str, baseline: float, attention: float, seed: int = 7) -> list[dict]:
    return [
        {"seed": seed, "appliance": appliance, "model": "baseline", "mae": baseline},
        {"seed": seed, "appliance": appliance, "model": "attention", "mae": attention},
    ]


def test_macro_uses_mean_of_per_appliance_reductions(work_dir):
    path = work_dir / "runs.json"
    _write_batch(
        path,
        _rows("fridge", 10.0, 9.0) + _rows("kettle", 20.0, 19.0),
    )
    summary = summarise(load_batch(path))
    assert summary["fridge"]["reduction_pct"] == pytest.approx(10.0)
    assert summary["kettle"]["reduction_pct"] == pytest.approx(5.0)

    figures = macro(summary)
    assert figures["per_appliance_mean"] == pytest.approx(7.5)
    assert figures["aggregate"] == pytest.approx(100 * (1 - 28.0 / 30.0))
    assert figures["n_appliances"] == 2


def test_thresholds_are_the_documented_ones():
    assert BAD == 6.0
    assert GOOD == 8.0


def test_multiple_seeds_are_averaged(work_dir):
    path = work_dir / "runs.json"
    _write_batch(path, _rows("fridge", 10.0, 9.0, seed=7) + _rows("fridge", 12.0, 9.0, seed=17))
    summary = summarise(load_batch(path))
    assert summary["fridge"]["baseline"] == pytest.approx(11.0)
    assert summary["fridge"]["attention"] == pytest.approx(9.0)
    assert summary["fridge"]["n_seeds"] == 2


def test_missing_appliance_is_skipped(work_dir):
    path = work_dir / "runs.json"
    _write_batch(path, _rows("fridge", 10.0, 9.0))  # no kettle rows at all
    summary = summarise(load_batch(path))
    assert list(summary) == ["fridge"]
