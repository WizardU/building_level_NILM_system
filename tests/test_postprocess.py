"""Unit tests for the event post-processing library (``eval.postprocess``)."""

from __future__ import annotations

import numpy as np
import pytest

from eval.postprocess import (
    PostprocessConfig,
    drop_short_on_runs,
    evaluate_postprocess,
    event_scores_from_states,
    fill_short_off_gaps,
    grid_search,
    hysteresis_state,
    match_events,
    postprocess_power,
    postprocess_state,
    pr_curve,
    retune_for_period,
    rising_events,
    state_scores_from_states,
)


# --------------------------------------------------------------------------- config


def test_config_defaults_off_threshold_to_a_fraction_of_on():
    cfg = PostprocessConfig(on_threshold=200.0)
    assert cfg.resolved_off_threshold() == pytest.approx(120.0)


def test_config_rejects_negative_threshold():
    with pytest.raises(ValueError):
        PostprocessConfig(on_threshold=-1.0)


def test_config_rejects_negative_dwell():
    with pytest.raises(ValueError):
        PostprocessConfig(on_threshold=100.0, min_on_samples=-2)


def test_config_rejects_off_above_on():
    with pytest.raises(ValueError):
        PostprocessConfig(on_threshold=100.0, off_threshold=150.0)


def test_config_dict_roundtrip():
    cfg = PostprocessConfig(on_threshold=120.0, off_threshold=72.0, min_on_samples=2, min_off_samples=3)
    assert PostprocessConfig.from_dict(cfg.to_dict()) == cfg


def test_config_to_dict_resolves_the_implicit_off_threshold():
    cfg = PostprocessConfig(on_threshold=100.0)
    assert cfg.to_dict()["off_threshold"] == pytest.approx(60.0)


def test_without_dwell_keeps_thresholds():
    cfg = PostprocessConfig(on_threshold=100.0, off_threshold=50.0, min_on_samples=4, min_off_samples=5)
    bare = cfg.without_dwell()
    assert (bare.min_on_samples, bare.min_off_samples) == (0, 0)
    assert bare.on_threshold == cfg.on_threshold


# --------------------------------------------------------------------------- hysteresis


def test_hysteresis_holds_state_between_thresholds():
    power = [0.0, 120.0, 80.0, 40.0, 0.0]
    state = hysteresis_state(power, on_threshold=100.0, off_threshold=50.0)
    assert state.tolist() == [False, True, True, False, False]


def test_hysteresis_ignores_a_dip_that_never_reaches_the_off_threshold():
    power = [120.0, 60.0, 55.0, 120.0]
    assert hysteresis_state(power, 100.0, 50.0).tolist() == [True, True, True, True]


def test_hysteresis_with_equal_thresholds_is_plain_thresholding():
    rng = np.random.default_rng(0)
    power = rng.uniform(0, 200, 500)
    cfg = PostprocessConfig(on_threshold=100.0, off_threshold=100.0)
    np.testing.assert_array_equal(postprocess_state(power, cfg), power >= 100.0)


def test_hysteresis_rejects_off_above_on():
    with pytest.raises(ValueError):
        hysteresis_state([1.0, 2.0], on_threshold=1.0, off_threshold=3.0)


def test_hysteresis_on_empty_input():
    assert hysteresis_state([], 10.0, 5.0).size == 0


def test_hysteresis_rejects_non_finite_values():
    with pytest.raises(ValueError):
        hysteresis_state([1.0, np.nan], 10.0, 5.0)


# --------------------------------------------------------------------------- dwell


def test_drop_short_on_runs_removes_blips_only():
    # a 3-sample burst survives, the single-sample blip is discarded
    state = np.array([1, 1, 1, 0, 0, 0, 1, 0, 0, 1, 1, 1, 1], dtype=bool)
    out = drop_short_on_runs(state, min_samples=3)
    assert out.tolist() == [
        True, True, True, False, False, False, False, False, False, True, True, True, True
    ]


def test_drop_short_on_runs_is_a_noop_for_minimum_two():
    state = np.array([1, 0], dtype=bool)
    assert drop_short_on_runs(state, min_samples=1).tolist() == state.tolist()


def test_fill_short_off_gaps_only_bridges_interior_gaps():
    #         on  on  gap  on  (leading/trailing off must stay off)
    state = np.array([0, 1, 1, 0, 1, 1, 0, 1, 1, 0], dtype=bool)
    out = fill_short_off_gaps(state, max_gap=1)
    assert out.tolist() == [False, True, True, True, True, True, True, True, True, False]


def test_fill_short_off_gaps_leaves_long_gaps():
    state = np.array([1, 0, 0, 1], dtype=bool)
    assert fill_short_off_gaps(state, max_gap=1).tolist() == state.tolist()


def test_fill_short_off_gaps_disabled_when_zero():
    state = np.array([1, 0, 1], dtype=bool)
    assert fill_short_off_gaps(state, max_gap=0).tolist() == state.tolist()


def test_postprocess_fills_a_gap_then_applies_the_on_dwell():
    # A 5-sample ON burst split by a 1-sample dropout, with min_on=6: gap fill
    # has to happen first, otherwise both halves would be discarded.
    power = [0, 300, 300, 10, 300, 300, 300, 0]
    cfg = PostprocessConfig(on_threshold=200.0, off_threshold=100.0, min_on_samples=6, min_off_samples=1)
    state = postprocess_state(power, cfg)
    assert state.tolist() == [False, True, True, True, True, True, True, False]


def test_postprocess_power_is_zero_where_state_is_off():
    power = [0.0, 300.0, 10.0, 300.0]
    cfg = PostprocessConfig(on_threshold=200.0, off_threshold=100.0, min_on_samples=0)
    gated = postprocess_power(power, cfg)
    assert gated.tolist() == [0.0, 300.0, 0.0, 300.0]


# --------------------------------------------------------------------------- events


def test_rising_events_finds_off_to_on_transitions():
    state = np.array([0, 1, 1, 0, 0, 1, 0], dtype=bool)
    assert rising_events(state).tolist() == [1, 5]


def test_rising_events_needs_at_least_two_samples():
    assert rising_events(np.array([True])).size == 0


def test_match_events_is_one_to_one():
    # two predictions both near a single true event: only one may match
    matched, n_pred, n_true = match_events([100], [98, 102], tol=5)
    assert (matched, n_pred, n_true) == (1, 2, 1)


def test_match_events_respects_the_tolerance_boundary():
    assert match_events([100], [110], tol=10)[0] == 1
    assert match_events([100], [111], tol=10)[0] == 0


def test_match_events_prefers_the_nearest_candidate():
    matched, _, _ = match_events([50, 100], [101, 49], tol=10)
    assert matched == 2


def test_match_events_without_true_events_counts_every_false_positive():
    matched, n_pred, n_true = match_events([], [5, 9], tol=3)
    assert (matched, n_pred, n_true) == (0, 2, 0)


def test_event_scores_perfect_prediction():
    state = np.array([0, 1, 1, 1, 0, 0, 1, 1, 0], dtype=bool)
    scores = event_scores_from_states(state, state)
    assert scores["event_f1"] == pytest.approx(1.0)
    assert scores["event_true"] == scores["event_matched"] == 2


def test_event_scores_without_any_event_is_zero_not_an_error():
    scores = event_scores_from_states(np.zeros(20, bool), np.zeros(20, bool))
    assert scores["event_f1"] == 0.0


def test_state_scores_perfect_and_empty_cases():
    perfect = state_scores_from_states(np.array([0, 1, 1], bool), np.array([0, 1, 1], bool))
    assert perfect["state_f1"] == pytest.approx(1.0)
    assert perfect["state_accuracy"] == pytest.approx(1.0)
    empty = state_scores_from_states(np.zeros(5, bool), np.zeros(5, bool))
    assert empty["state_f1"] == 0.0


def test_state_scores_reject_shape_mismatch():
    with pytest.raises(ValueError):
        state_scores_from_states(np.zeros(3, bool), np.zeros(4, bool))


# --------------------------------------------------------------------------- evaluation


def test_evaluate_postprocess_reconciles_mae_with_the_gated_signal():
    # Two sub-threshold false positives: gating should cut their contribution.
    y_true = np.array([0.0, 0.0, 0.0, 0.0])
    y_pred = np.array([0.0, 60.0, 100.0, 0.0])
    cfg = PostprocessConfig(on_threshold=100.0, off_threshold=60.0)
    metrics = evaluate_postprocess(y_true, y_pred, cfg)
    assert metrics["mae_raw"] == pytest.approx(40.0)
    assert metrics["mae_post"] == pytest.approx(25.0)
    assert metrics["event_true"] == 0
    assert metrics["event_pred"] == 1


def test_evaluate_postprocess_rejects_shape_mismatch():
    with pytest.raises(ValueError):
        evaluate_postprocess(np.zeros(3), np.zeros(4), PostprocessConfig(on_threshold=1.0))


def test_grid_search_recovers_a_planted_operating_point():
    # Build a signal where a 1-sample blip must be removed and a real burst kept.
    rng = np.random.default_rng(7)
    n = 400
    y_true = np.zeros(n)
    y_true[100:140] = 500.0
    y_pred = np.zeros(n)
    y_pred[100:140] = 480.0
    y_pred[300] = 500.0  # isolated false positive
    y_pred += rng.normal(0, 2.0, n)

    cfg, metrics, rows = grid_search(y_true, y_pred, base_threshold=200.0, min_on=(0, 2, 3, 5))
    assert len(rows) > 0
    assert metrics["event_f1"] == pytest.approx(1.0)
    assert cfg.min_on_samples >= 2  # the single-sample blip is filtered


def test_grid_search_honours_the_recall_floor():
    rng = np.random.default_rng(11)
    n = 300
    y_true = np.zeros(n)
    y_true[50:90] = 500.0
    y_true[150:200] = 400.0
    y_pred = y_true * 0.9 + rng.normal(0, 1.0, n)

    _, unconstrained, rows = grid_search(y_true, y_pred, 200.0)
    _, constrained, _ = grid_search(y_true, y_pred, 200.0, min_recall=0.99)
    assert constrained["event_recall"] >= 0.99
    assert constrained["event_f1"] <= unconstrained["event_f1"] + 1e-9


def test_pr_curve_is_bounded_and_ordered():
    rng = np.random.default_rng(3)
    y_true = (rng.uniform(0, 1000, 600) > 800).astype(float) * 500
    y_pred = y_true * 0.8 + rng.normal(0, 20, 600)
    cfg = PostprocessConfig(on_threshold=200.0, off_threshold=120.0)
    points = pr_curve(y_true, y_pred, cfg, thresholds=[100, 200, 300, 400])
    assert len(points) == 4
    thresholds = [p["on_threshold"] for p in points]
    assert thresholds == sorted(thresholds)
    for point in points:
        assert 0.0 <= point["event_precision"] <= 1.0
        assert 0.0 <= point["event_recall"] <= 1.0
        assert 0.0 <= point["event_f1"] <= 1.0


# --------------------------------------------------------------------------- sampling period


def test_retune_for_period_scales_dwell_to_a_faster_period():
    cfg = PostprocessConfig(on_threshold=100.0, min_on_samples=3, min_off_samples=1)
    retuned = retune_for_period(cfg, source_period_s=6, target_period_s=1)
    assert retuned.min_on_samples == 18
    assert retuned.min_off_samples == 6
    assert retuned.on_threshold == cfg.on_threshold


def test_retune_for_period_is_a_noop_for_the_same_period():
    cfg = PostprocessConfig(on_threshold=100.0, min_on_samples=3)
    assert retune_for_period(cfg, 6, 6) is cfg


def test_retune_for_period_keeps_zero_dwell_at_zero():
    cfg = PostprocessConfig(on_threshold=100.0, min_on_samples=0, min_off_samples=0)
    retuned = retune_for_period(cfg, 6, 1)
    assert (retuned.min_on_samples, retuned.min_off_samples) == (0, 0)


def test_retune_for_period_never_rounds_a_dwell_to_zero():
    # one sample at 1 s is a sixth of a sample at 6 s: keep it at one, not zero
    cfg = PostprocessConfig(on_threshold=100.0, min_on_samples=1, min_off_samples=1)
    retuned = retune_for_period(cfg, source_period_s=1, target_period_s=6)
    assert (retuned.min_on_samples, retuned.min_off_samples) == (1, 1)
