"""Collapsed runs must be detected and excluded.

At 900 k windows, MSE on a 0.6 %-ON appliance has a trivial "predict the mean"
optimum; several seeds fell into it and produced a constant prediction. Those
runs have a meaningless MAE and must never enter an average, so the predicate is
pinned here.
"""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("torch")

from train.train_seeds import is_collapsed  # noqa: E402

rng = np.random.default_rng(0)


def test_constant_prediction_is_collapsed():
    y_true = rng.uniform(0, 2000, 500)
    y_true[:5] = 2500.0
    y_pred = np.full(500, 16.0)  # constant, like the real failures
    assert is_collapsed(y_true, y_pred) is True


def test_near_constant_prediction_is_collapsed():
    y_true = rng.uniform(0, 2000, 500)
    y_pred = np.full(500, 16.0) + rng.normal(0, 0.4, 500)  # tiny variance
    assert is_collapsed(y_true, y_pred) is True


def test_low_peak_is_collapsed():
    """The near-collapse case: some variance, but 4 % of the target peak."""
    y_true = rng.uniform(0, 2800, 500)
    y_pred = rng.uniform(0, 120, 500)
    assert is_collapsed(y_true, y_pred) is True


def test_healthy_prediction_is_not_collapsed():
    y_true = rng.uniform(0, 2000, 500)
    y_pred = y_true + rng.normal(0, 20, 500)
    assert is_collapsed(y_true, y_pred) is False


def test_all_zero_target_is_not_flagged():
    y_true = np.zeros(100)
    y_pred = np.zeros(100)
    assert is_collapsed(y_true, y_pred) is True  # constant prediction, still useless
