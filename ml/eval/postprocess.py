"""Event-level post-processing for NILM inference.

The disaggregators emit a continuous power estimate per sample. Thresholding it
directly (one ON threshold, no temporal logic) produces fragmented ON runs and
isolated spikes, which costs event-level precision on short events (microwave,
kettle) and inflates the event count.

This module adds the standard three-stage operating-point logic:

1. **Hysteresis** -- a two-threshold latch. The appliance turns ON when the
   estimate reaches ``on_threshold`` and only turns OFF once it falls to
   ``off_threshold`` (``off_threshold < on_threshold``). A single threshold
   chatters on a signal that hovers near it.
2. **Minimum ON dwell** -- an ON run shorter than ``min_on_samples`` is treated
   as noise and dropped.
3. **Minimum OFF dwell (gap fill)** -- an OFF gap shorter than
   ``min_off_samples`` that is surrounded by ON on both sides is bridged, so one
   physical cycle is not reported as two events.

Everything is vectorised and depends only on NumPy, so the evaluation scripts
and the serving path can share exactly the same logic.

Sample units are samples at the dataset period (6 s for UK-DALE), *not* seconds.
``retune_for_period`` converts a config authored at one period to another.

Event scores here are computed from state transitions (rising edges of the
post-processed binary state), not by re-thresholding the power estimate.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Iterable, Sequence

import numpy as np

__all__ = [
    "PostprocessConfig",
    "default_off_fraction",
    "hysteresis_state",
    "drop_short_on_runs",
    "fill_short_off_gaps",
    "postprocess_state",
    "postprocess_power",
    "rising_events",
    "match_events",
    "event_scores_from_states",
    "state_scores_from_states",
    "evaluate_postprocess",
    "grid_search",
    "pr_curve",
    "retune_for_period",
]

#: Default OFF threshold as a fraction of the ON threshold.
DEFAULT_OFF_FRACTION = 0.6


def default_off_fraction(on_threshold: float, fraction: float = DEFAULT_OFF_FRACTION) -> float:
    """Return the default OFF threshold for a given ON threshold."""
    return float(on_threshold) * float(fraction)


@dataclass(frozen=True)
class PostprocessConfig:
    """Operating point for one appliance.

    ``off_threshold=None`` means ``on_threshold * DEFAULT_OFF_FRACTION``.
    ``min_on_samples`` / ``min_off_samples`` are dwell lengths in samples.
    """

    on_threshold: float
    off_threshold: float | None = None
    min_on_samples: int = 0
    min_off_samples: int = 0

    def __post_init__(self) -> None:
        if self.on_threshold < 0:
            raise ValueError(f"on_threshold must be >= 0, got {self.on_threshold}")
        if self.min_on_samples < 0 or self.min_off_samples < 0:
            raise ValueError("dwell lengths must be >= 0")
        if self.resolved_off_threshold() > self.on_threshold:
            raise ValueError(
                f"off_threshold ({self.resolved_off_threshold()}) must not exceed "
                f"on_threshold ({self.on_threshold})"
            )

    def resolved_off_threshold(self) -> float:
        if self.off_threshold is None:
            return default_off_fraction(self.on_threshold)
        return float(self.off_threshold)

    def to_dict(self) -> dict:
        return {
            "on_threshold": round(float(self.on_threshold), 3),
            "off_threshold": round(self.resolved_off_threshold(), 3),
            "min_on_samples": int(self.min_on_samples),
            "min_off_samples": int(self.min_off_samples),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PostprocessConfig":
        return cls(
            on_threshold=float(data["on_threshold"]),
            off_threshold=(
                None if data.get("off_threshold") is None else float(data["off_threshold"])
            ),
            min_on_samples=int(data.get("min_on_samples", 0)),
            min_off_samples=int(data.get("min_off_samples", 0)),
        )

    def without_dwell(self) -> "PostprocessConfig":
        """Same thresholds, no temporal logic (the thresholding baseline)."""
        return replace(self, min_on_samples=0, min_off_samples=0)


def _as_float_1d(values: Iterable[float], name: str) -> np.ndarray:
    arr = np.asarray(values, dtype=np.float64).reshape(-1)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} contains non-finite values")
    return arr


def hysteresis_state(
    power: Sequence[float],
    on_threshold: float,
    off_threshold: float,
) -> np.ndarray:
    """Two-threshold latch: ON at ``on_threshold``, OFF only at ``off_threshold``.

    Implemented as a forward fill of the most recent switch marker, so it is
    O(n) and allocation-light. Before the first marker the state is OFF.
    """
    pred = _as_float_1d(power, "power")
    on = float(on_threshold)
    off = float(off_threshold)
    if off > on:
        raise ValueError(f"off_threshold ({off}) must not exceed on_threshold ({on})")
    if pred.size == 0:
        return np.zeros(0, dtype=bool)

    n = pred.size
    # +1 marks a switch ON, -1 a switch OFF, 0 no information.
    markers = np.zeros(n, dtype=np.int8)
    markers[pred >= on] = 1
    # A sample at/below OFF wins over an ON marker; when both thresholds are
    # equal this must stay a plain single-threshold rule (ON at >= threshold).
    markers[(pred <= off) & (pred < on)] = -1
    last_index = np.maximum.accumulate(np.where(markers != 0, np.arange(n), -1))
    state = np.zeros(n, dtype=bool)
    seen = last_index >= 0
    state[seen] = markers[last_index[seen]] == 1
    return state


def _runs(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Run-length encode a boolean array -> (values, starts, lengths).

    Every run is returned, ON and OFF alike, so callers can reason about gaps
    without a second scan.
    """
    n = mask.size
    if n == 0:
        return np.zeros(0, bool), np.zeros(0, np.int64), np.zeros(0, np.int64)
    # a new run starts wherever the value differs from the previous sample
    change = np.flatnonzero(mask[1:] != mask[:-1]) + 1
    starts = np.concatenate(([0], change))
    ends = np.concatenate((change, [n]))
    return mask[starts], starts, ends - starts


def drop_short_on_runs(state: Sequence[bool], min_samples: int) -> np.ndarray:
    """Set ON runs shorter than ``min_samples`` to OFF (minimum ON dwell)."""
    mask = np.asarray(state, dtype=bool).copy()
    if min_samples <= 1 or mask.size == 0:
        return mask
    values, starts, lengths = _runs(mask)
    for value, start, length in zip(values, starts, lengths):
        if value and length < min_samples:
            mask[start : start + length] = False
    return mask


def fill_short_off_gaps(state: Sequence[bool], max_gap: int) -> np.ndarray:
    """Bridge interior OFF gaps of at most ``max_gap`` samples (gap fill).

    Leading and trailing OFF runs are never filled: they are not gaps between
    two ON periods, they are the appliance being off before/after the window.
    """
    mask = np.asarray(state, dtype=bool).copy()
    if max_gap <= 0 or mask.size < 3:
        return mask
    values, starts, lengths = _runs(mask)
    last = len(values) - 1
    for idx, (value, start, length) in enumerate(zip(values, starts, lengths)):
        if value:
            continue
        if idx == 0 or idx == last:
            continue  # boundary gap, keep OFF
        if length <= max_gap:
            mask[start : start + length] = True
    return mask


def postprocess_state(power: Sequence[float], cfg: PostprocessConfig) -> np.ndarray:
    """Apply hysteresis -> gap fill -> minimum ON dwell, in that order.

    Gap fill runs before the ON dwell so that a fragmented burst is merged into
    one run *before* short-run removal can discard its halves.
    """
    state = hysteresis_state(power, cfg.on_threshold, cfg.resolved_off_threshold())
    state = fill_short_off_gaps(state, cfg.min_off_samples)
    state = drop_short_on_runs(state, cfg.min_on_samples)
    return state


def postprocess_power(power: Sequence[float], cfg: PostprocessConfig) -> np.ndarray:
    """Gated power estimate: the raw estimate where ON, 0 W where OFF.

    This keeps energy accounting consistent with the reported state.
    """
    pred = _as_float_1d(power, "power")
    state = postprocess_state(pred, cfg)
    return np.where(state, pred, 0.0)


def rising_events(state: Sequence[bool]) -> np.ndarray:
    """Indices of OFF -> ON transitions."""
    mask = np.asarray(state, dtype=bool).reshape(-1)
    if mask.size < 2:
        return np.zeros(0, dtype=np.int64)
    return np.flatnonzero((~mask[:-1]) & mask[1:]) + 1


def match_events(
    true_events: Sequence[int],
    pred_events: Sequence[int],
    tol: int = 10,
) -> tuple[int, int, int]:
    """Greedy one-to-one matching within ``tol`` samples -> (matched, tp+fp, tp+fn)."""
    true_ev = np.asarray(true_events, dtype=np.int64).reshape(-1)
    pred_ev = np.asarray(pred_events, dtype=np.int64).reshape(-1)
    if pred_ev.size == 0:
        return 0, 0, int(true_ev.size)
    if true_ev.size == 0:
        return 0, int(pred_ev.size), 0

    # Greedy nearest-first matching: sort candidate pairs by distance.
    distances = np.abs(true_ev[:, None] - pred_ev[None, :]).astype(np.int64)
    rows, cols = np.nonzero(distances <= tol)
    if rows.size == 0:
        return 0, int(pred_ev.size), int(true_ev.size)
    order = np.argsort(distances[rows, cols], kind="stable")
    used_true: set[int] = set()
    used_pred: set[int] = set()
    for k in order:
        r, c = int(rows[k]), int(cols[k])
        if r in used_true or c in used_pred:
            continue
        used_true.add(r)
        used_pred.add(c)
    matched = len(used_true)
    return matched, int(pred_ev.size), int(true_ev.size)


def event_scores_from_states(
    true_state: Sequence[bool],
    pred_state: Sequence[bool],
    tol: int = 10,
) -> dict[str, float]:
    """Event-level precision / recall / F1 from binary states."""
    true_ev = rising_events(true_state)
    pred_ev = rising_events(pred_state)
    matched, n_pred, n_true = match_events(true_ev, pred_ev, tol)
    precision = matched / n_pred if n_pred else 0.0
    recall = matched / n_true if n_true else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "event_precision": float(precision),
        "event_recall": float(recall),
        "event_f1": float(f1),
        "event_true": int(n_true),
        "event_pred": int(n_pred),
        "event_matched": int(matched),
    }


def state_scores_from_states(
    true_state: Sequence[bool],
    pred_state: Sequence[bool],
) -> dict[str, float]:
    """Per-sample state precision / recall / F1 / accuracy."""
    t = np.asarray(true_state, dtype=bool).reshape(-1)
    p = np.asarray(pred_state, dtype=bool).reshape(-1)
    if t.shape != p.shape:
        raise ValueError(f"shape mismatch: {t.shape} vs {p.shape}")
    tp = int(np.sum(t & p))
    fp = int(np.sum(~t & p))
    fn = int(np.sum(t & ~p))
    tn = int(np.sum(~t & ~p))
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    accuracy = (tp + tn) / max(t.size, 1)
    return {
        "state_precision": float(precision),
        "state_recall": float(recall),
        "state_f1": float(f1),
        "state_accuracy": float(accuracy),
    }


def evaluate_postprocess(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    cfg: PostprocessConfig,
    event_tol: int = 10,
) -> dict[str, float]:
    """Full operating-point report for one appliance and one split.

    The state is derived from ``cfg``; events are the rising edges of that
    state. ``mae_post`` is the MAE of the gated power estimate, so the
    energy/accuracy cost of suppressing false ON periods is visible.
    """
    true = _as_float_1d(y_true, "y_true")
    pred = _as_float_1d(y_pred, "y_pred")
    if true.shape != pred.shape:
        raise ValueError(f"shape mismatch: {true.shape} vs {pred.shape}")

    true_state = true >= cfg.on_threshold
    pred_state = postprocess_state(pred, cfg)
    gated = np.where(pred_state, pred, 0.0)

    out: dict[str, float] = {
        "mae_raw": float(np.mean(np.abs(true - pred))),
        "mae_post": float(np.mean(np.abs(true - gated))),
        "rmse_post": float(np.sqrt(np.mean((true - gated) ** 2))),
        "on_ratio_true": float(np.mean(true_state)) if true.size else 0.0,
        "on_ratio_pred": float(np.mean(pred_state)) if pred_state.size else 0.0,
    }
    out.update(state_scores_from_states(true_state, pred_state))
    out.update(event_scores_from_states(true_state, pred_state, tol=event_tol))
    out.update(cfg.to_dict())
    return out


def _candidate_grid(
    base_threshold: float,
    on_ratios: Sequence[float],
    off_fractions: Sequence[float],
    min_on: Sequence[int],
    min_off: Sequence[int],
) -> Iterable[PostprocessConfig]:
    seen: set[tuple] = set()
    for on_ratio in on_ratios:
        on = float(base_threshold) * float(on_ratio)
        for off_fraction in off_fractions:
            off = on * float(off_fraction)
            for d_on in min_on:
                for d_off in min_off:
                    key = (round(on, 6), round(off, 6), int(d_on), int(d_off))
                    if key in seen:
                        continue
                    seen.add(key)
                    yield PostprocessConfig(
                        on_threshold=on,
                        off_threshold=off,
                        min_on_samples=int(d_on),
                        min_off_samples=int(d_off),
                    )


DEFAULT_ON_RATIOS = (0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.2, 1.5)
DEFAULT_OFF_FRACTIONS = (0.4, 0.6, 0.8)
DEFAULT_MIN_ON = (0, 1, 2, 3, 5)
DEFAULT_MIN_OFF = (0, 2, 5)


def grid_search(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    base_threshold: float,
    *,
    on_ratios: Sequence[float] = DEFAULT_ON_RATIOS,
    off_fractions: Sequence[float] = DEFAULT_OFF_FRACTIONS,
    min_on: Sequence[int] = DEFAULT_MIN_ON,
    min_off: Sequence[int] = DEFAULT_MIN_OFF,
    event_tol: int = 10,
    objective: str = "event_f1",
    tie_break: str = "state_f1",
    min_recall: float | None = None,
) -> tuple[PostprocessConfig, dict[str, float], list[dict[str, float]]]:
    """Exhaustive search on a validation split.

    Maximises ``objective`` (event F1 by default), breaking ties with
    ``tie_break``. When ``min_recall`` is given, candidates whose validation
    recall is below it are skipped (an operational recall floor); if nothing
    clears the floor the unconstrained optimum is returned instead.

    Returns ``(best_config, best_metrics, all_rows)``; the full row list is what
    a PR/operating-point table is built from.
    """
    rows: list[dict[str, float]] = []
    best_cfg: PostprocessConfig | None = None
    best_score = (-np.inf, -np.inf)
    constrained_cfg: PostprocessConfig | None = None
    constrained_score = (-np.inf, -np.inf)

    for cfg in _candidate_grid(base_threshold, on_ratios, off_fractions, min_on, min_off):
        metrics = evaluate_postprocess(y_true, y_pred, cfg, event_tol=event_tol)
        rows.append(metrics)
        score = (float(metrics.get(objective, 0.0)), float(metrics.get(tie_break, 0.0)))
        if score > best_score:
            best_score = score
            best_cfg = cfg
        if min_recall is not None and float(metrics["event_recall"]) >= min_recall:
            if score > constrained_score:
                constrained_score = score
                constrained_cfg = cfg

    chosen = constrained_cfg if constrained_cfg is not None else best_cfg
    if chosen is None:  # pragma: no cover - grid is never empty
        raise RuntimeError("empty post-processing grid")
    best = evaluate_postprocess(y_true, y_pred, chosen, event_tol=event_tol)
    return chosen, best, rows


def pr_curve(
    y_true: Sequence[float],
    y_pred: Sequence[float],
    cfg: PostprocessConfig,
    thresholds: Sequence[float],
    event_tol: int = 10,
) -> list[dict[str, float]]:
    """Event-level precision/recall as the ON threshold is swept.

    The dwell parameters of ``cfg`` are kept; only the two thresholds move
    together (OFF stays at the same fraction of ON).
    """
    points: list[dict[str, float]] = []
    true = _as_float_1d(y_true, "y_true")
    for threshold in thresholds:
        on = float(threshold)
        if on <= 0:
            continue
        off_fraction = cfg.resolved_off_threshold() / cfg.on_threshold if cfg.on_threshold else 0.0
        swept = replace(
            cfg,
            on_threshold=on,
            off_threshold=max(on * off_fraction, 0.0),
        )
        metrics = evaluate_postprocess(true, y_pred, swept, event_tol=event_tol)
        points.append(
            {
                "on_threshold": on,
                "event_precision": metrics["event_precision"],
                "event_recall": metrics["event_recall"],
                "event_f1": metrics["event_f1"],
                "state_f1": metrics["state_f1"],
                "mae_post": metrics["mae_post"],
            }
        )
    return points


def retune_for_period(cfg: PostprocessConfig, source_period_s: int, target_period_s: int) -> PostprocessConfig:
    """Rescale dwell lengths (samples) from one sampling period to another.

    Thresholds are in watts and unchanged; only the dwell counts are rescaled.
    A config authored for 6 s data keeps its wall-clock dwell when re-expressed
    for 1 s data (3 samples at 6 s -> 18 samples at 1 s).
    """
    if source_period_s <= 0 or target_period_s <= 0:
        raise ValueError("sampling periods must be positive")
    if source_period_s == target_period_s:
        return cfg

    def _scale(n: int) -> int:
        if n <= 0:
            return 0
        seconds = n * source_period_s
        scaled = int(round(seconds / target_period_s))
        return max(scaled, 1)

    return replace(
        cfg,
        min_on_samples=_scale(cfg.min_on_samples),
        min_off_samples=_scale(cfg.min_off_samples),
    )
