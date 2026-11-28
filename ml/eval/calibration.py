"""Guarded ON-threshold calibration (torch-free).

This module contains the calibration rule used by both the training loop and the
tests. It deliberately imports only numpy and `train.metrics`, so the CI ML job
can run it without installing torch.

The rule is registered in ALGORITHM_PROTOCOL.md §7.1:

* a validation split with fewer than 1 % positives is not calibrated (the
  default threshold is kept);
* the calibrated threshold never drops below 0.5 x the appliance threshold —
  on cross-building data the quantile search collapsed to 4 W for the REDD
  washing machine.
"""

from __future__ import annotations

import numpy as np

from train.metrics import event_scores

MIN_CALIBRATION_FRACTION = 0.5  # never calibrate below half the appliance threshold
MIN_CALIBRATION_ON_RATIO = 0.01  # refuse to calibrate a split with < 1 % positives


def calibrate_threshold(
    y_true: np.ndarray, y_pred: np.ndarray, default: float
) -> tuple[float, float]:
    """Pick the ON threshold that maximises event-level F1 on a validation split."""
    if len(y_pred) == 0:
        return default, 0.0
    if len(y_true) and float(np.mean(y_true >= default)) < MIN_CALIBRATION_ON_RATIO:
        return default, 0.0
    positives = y_pred[y_pred > 0]
    if positives.size == 0:
        return default, 0.0
    candidates = np.unique(
        np.concatenate(
            [
                np.quantile(positives, np.linspace(0.50, 0.995, 40)),
                np.array([default, 25.0, 50.0, 100.0, 200.0, 500.0]),
            ]
        )
    )
    candidates = candidates[candidates >= default * MIN_CALIBRATION_FRACTION]
    if candidates.size == 0:
        return default, 0.0
    best_t, best_f1 = default, -1.0
    for t in candidates:
        score = event_scores(y_true, y_pred, float(t))["f1"]
        if score > best_f1:
            best_t, best_f1 = float(t), float(score)
    return best_t, float(best_f1)
