"""A4: guarded threshold calibration and the evaluability gate.

Two failure modes observed on cross-building data are covered here:

* a split with almost no appliance activity must not be calibrated;
* the quantile search must not collapse the threshold below 0.5 x default
  (the REDD washing machine threshold fell to 4 W).
"""

from __future__ import annotations

import numpy as np

from eval.calibration import MIN_CALIBRATION_FRACTION, calibrate_threshold
from train.metrics import evaluate_all


def test_empty_prediction_keeps_default():
    threshold, f1 = calibrate_threshold(np.zeros(10, dtype=np.float32), np.zeros(10, dtype=np.float32), 100.0)
    assert threshold == 100.0
    assert f1 == 0.0


def test_split_without_activity_is_not_calibrated():
    y_true = np.zeros(1000, dtype=np.float32)
    y_pred = np.zeros(1000, dtype=np.float32)
    threshold, f1 = calibrate_threshold(y_true, y_pred, 100.0)
    assert threshold == 100.0
    assert f1 == 0.0


def test_sparse_activity_below_one_percent_is_not_calibrated():
    y_true = np.zeros(1000, dtype=np.float32)
    y_true[500:505] = 500.0  # 0.5 % positives
    y_pred = np.zeros(1000, dtype=np.float32)
    y_pred[500:505] = 480.0
    threshold, _ = calibrate_threshold(y_true, y_pred, 100.0)
    assert threshold == 100.0


def test_calibration_never_drops_below_half_default():
    rng = np.random.default_rng(0)
    y_true = np.zeros(1000, dtype=np.float32)
    y_true[::20] = 500.0  # 5 % positives
    y_pred = np.clip(rng.normal(2.0, 1.0, 1000), 0.0, None).astype(np.float32)  # 1-5 W predictions
    threshold, _ = calibrate_threshold(y_true, y_pred, 100.0)
    assert threshold >= 100.0 * MIN_CALIBRATION_FRACTION


def test_evaluate_all_flags_non_evaluable_split():
    metrics = evaluate_all(np.zeros(1000), np.zeros(1000), 100.0)
    assert metrics["evaluable"] is False
    assert metrics["on_ratio"] == 0.0


def test_evaluate_all_accepts_active_split():
    y = np.concatenate([np.zeros(900, dtype=np.float32), np.full(100, 500.0, dtype=np.float32)])
    metrics = evaluate_all(y, y, 100.0)
    assert metrics["evaluable"] is True
    assert abs(metrics["on_ratio"] - 0.1) < 1e-6
