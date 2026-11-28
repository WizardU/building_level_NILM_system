"""Unit tests for the metric definitions the reports quote (``train.metrics``)."""

from __future__ import annotations

import numpy as np
import pytest

from train.metrics import (
    classification_scores,
    evaluate_all,
    event_scores,
    mae,
    rmse,
    sae,
)


def test_mae_and_rmse_known_values():
    y_true = np.array([0.0, 10.0, 20.0])
    y_pred = np.array([0.0, 20.0, 20.0])
    assert mae(y_true, y_pred) == pytest.approx(10.0 / 3.0)
    assert rmse(y_true, y_pred) == pytest.approx(np.sqrt(100.0 / 3.0))


def test_metrics_are_zero_for_a_perfect_prediction():
    y = np.array([0.0, 5.0, 100.0])
    assert mae(y, y) == 0.0
    assert rmse(y, y) == 0.0
    assert sae(y, y) == 0.0


def test_sae_is_relative_energy_error():
    y_true = np.array([100.0, 100.0, 100.0, 100.0])
    y_pred = np.array([100.0, 100.0, 100.0, 200.0])
    assert sae(y_true, y_pred) == pytest.approx(0.25)


def test_sae_is_capped_for_sparse_targets():
    # denominator ~0: an all-zero target must not produce an unbounded score
    assert sae(np.zeros(5), np.zeros(5)) == 0.0
    assert sae(np.zeros(5), np.ones(5) * 10) == 1.0
    # a cap of 10 applies to extreme energy mismatch
    assert sae(np.array([1e-4, 1e-4]), np.array([1e6, 1e6])) <= 10.0


def test_classification_scores_perfect_and_empty():
    perfect = classification_scores(np.array([0.0, 1.0, 1.0]), np.array([0.0, 1.0, 1.0]), 0.5)
    assert perfect["precision"] == pytest.approx(1.0)
    assert perfect["recall"] == pytest.approx(1.0)
    assert perfect["f1"] == pytest.approx(1.0)
    assert perfect["accuracy"] == pytest.approx(1.0)

    empty = classification_scores(np.zeros(4), np.zeros(4), 0.5)
    assert empty["precision"] == 0.0
    assert empty["recall"] == 0.0
    assert empty["f1"] == 0.0
    assert empty["accuracy"] == pytest.approx(1.0)


def test_event_scores_match_within_tolerance():
    # one true ON period, one predicted ON period 5 samples later
    y_true = np.zeros(100)
    y_true[40:60] = 500.0
    y_pred = np.zeros(100)
    y_pred[45:65] = 500.0
    assert event_scores(y_true, y_pred, 100.0, tol=10)["f1"] == pytest.approx(1.0)
    assert event_scores(y_true, y_pred, 100.0, tol=2)["f1"] == 0.0


def test_event_scores_penalise_extra_events():
    y_true = np.zeros(100)
    y_true[40:50] = 500.0
    y_pred = np.zeros(100)
    y_pred[40:50] = 500.0
    y_pred[70:80] = 500.0  # additional false ON period
    scores = event_scores(y_true, y_pred, 100.0, tol=5)
    assert scores["precision"] == pytest.approx(0.5)
    assert scores["recall"] == pytest.approx(1.0)
    assert scores["f1"] == pytest.approx(2 / 3)


def test_event_scores_use_inclusive_threshold():
    # a sample exactly at the threshold counts as ON (>=), matching the plan
    y_true = np.array([0.0, 100.0, 0.0])
    y_pred = np.array([0.0, 100.0, 0.0])
    assert event_scores(y_true, y_pred, 100.0, tol=1)["f1"] == pytest.approx(1.0)


def test_evaluate_all_exposes_the_documented_keys():
    rng = np.random.default_rng(0)
    y_true = np.abs(rng.normal(50, 20, 200))
    y_pred = y_true + rng.normal(0, 3, 200)
    metrics = evaluate_all(y_true, y_pred, on_threshold=50.0, event_tol=5)
    for key in ("mae", "rmse", "sae"):
        assert key in metrics
    for prefix in ("state_", "event_"):
        for suffix in ("precision", "recall", "f1"):
            assert f"{prefix}{suffix}" in metrics
    assert metrics["mae"] > 0
