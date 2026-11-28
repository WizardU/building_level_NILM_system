"""Evaluate event post-processing on the servable ONNX models (UK-DALE house 1).

Per appliance, three numbers are produced:

* **baseline** -- plain thresholding at the checkpoint ON threshold, i.e. what
  ``train/metrics.evaluate_all`` reports today;
* **argmax** -- the post-processing configuration with the best *validation*
  event F1 (the obvious "tune on val" protocol);
* **recall floor** -- the best validation event F1 among configurations whose
  validation event recall clears ``--min-recall`` (an operational requirement:
  a detector that misses most switch-ons is useless even at high precision).

The selected configuration is then reported on **test**, untouched.

Artifacts (``ml/checkpoints`` unless ``--out-dir`` says otherwise):

* ``postprocess_summary.json`` -- baseline/argmax/recall-floor metrics on val
  and test, deltas, acceptance flag, ONNX SHA-256;
* ``postprocess_grid.csv`` -- every candidate evaluated on val;
* ``pr_curves/<appliance>.csv`` -- event precision/recall as ON is swept;
* ``report_build/figs/fig_postprocess_pr.png`` -- PR curves with both
  operating points and the microwave acceptance target.

Usage::

    cd ml
    .venv\\Scripts\\python.exe -m eval.postprocess_report
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np

from eval.postprocess import (
    DEFAULT_MIN_OFF,
    DEFAULT_MIN_ON,
    DEFAULT_OFF_FRACTIONS,
    DEFAULT_ON_RATIOS,
    PostprocessConfig,
    evaluate_postprocess,
    grid_search,
    pr_curve,
)
from inference.engine import InferenceEngine
from preprocess.config import PROCESSED_DIR, ROOT, SAMPLE_PERIOD_S

CKPT_DIR = ROOT / "ml" / "checkpoints"
FIG_DIR = ROOT / "report_build" / "figs"

#: Acceptance target from docs/PLAN_AND_RISKS.md（§B 改进目标）: microwave event F1 >= 0.45 (goal 0.50).
MICROWAVE_TARGET_EVENT_F1 = 0.45
METRIC_KEYS = ("event_f1", "event_precision", "event_recall", "state_f1", "mae_post")


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def load_split(appliance: str, split: str, stats: dict) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(y_true_watts, x_aggregate_watts)`` for one appliance/split.

    The HDF5 windows are stored normalised, so both tensors are mapped back to
    watts with the training statistics recorded in the checkpoint.
    """
    path = PROCESSED_DIR / f"ukdale_house1_{appliance}_{split}.h5"
    if not path.exists():
        raise FileNotFoundError(path)
    with h5py.File(path, "r") as handle:
        x_norm = handle["x"][:].astype(np.float32)
        y_norm = handle["y"][:].astype(np.float32)
    x = x_norm * stats["agg_std"] + stats["agg_mean"]
    y = y_norm * stats["y_std"] + stats["y_mean"]
    return y.astype(np.float64), x


def predict(engine: InferenceEngine, appliance: str, x: np.ndarray) -> np.ndarray:
    return np.asarray(engine.predict_batch(appliance, x), dtype=np.float64)


def baseline_config(threshold: float) -> PostprocessConfig:
    """Plain single-threshold rule: no hysteresis, no dwell."""
    return PostprocessConfig(
        on_threshold=float(threshold),
        off_threshold=float(threshold),
        min_on_samples=0,
        min_off_samples=0,
    )


def resolve_onnx(engine: InferenceEngine, appliance: str, meta: dict) -> Path:
    """Path to the ONNX actually being evaluated.

    With a ``model_manifest.json`` the file lives next to the manifest (e.g.
    ``serving/fridge_baseline_s7.onnx``) and each appliance may be a different
    architecture, so the manifest entry is authoritative.
    """
    entry = (engine.manifest or {}).get("appliances", {}).get(appliance, {})
    relative = entry.get("onnx") or meta.get("onnx")
    if relative:
        candidate = CKPT_DIR / relative
        if candidate.exists():
            return candidate
    return CKPT_DIR / f"{appliance}_attention.onnx"


def best_from_rows(rows: list[dict], min_recall: float | None) -> dict:
    """Pick the row with the best event F1, optionally under a recall floor."""
    candidates = rows
    if min_recall is not None:
        floored = [r for r in rows if float(r["event_recall"]) >= min_recall]
        if floored:
            candidates = floored
    return max(candidates, key=lambda r: (float(r["event_f1"]), float(r["state_f1"])))


def _r(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _metric_block(metrics: dict) -> dict:
    return {k: _r(metrics[k]) for k in METRIC_KEYS if k in metrics}


def run(args: argparse.Namespace) -> dict:
    engine = InferenceEngine(CKPT_DIR)
    appliances = args.appliances or engine.appliances
    missing = [a for a in appliances if a not in engine.appliances]
    if missing:
        raise SystemExit(f"No servable ONNX for: {missing} (available: {engine.appliances})")

    summary: dict = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "ukdale_house1",
        "sample_period_s": SAMPLE_PERIOD_S,
        "event_tol_samples": args.event_tol,
        "event_tol_seconds": args.event_tol * SAMPLE_PERIOD_S,
        "selection_split": "val",
        "report_split": "test",
        "recommended_protocol": "recall_floor",
        "min_recall": args.min_recall,
        "grid": {
            "on_ratios": list(DEFAULT_ON_RATIOS),
            "off_fractions": list(DEFAULT_OFF_FRACTIONS),
            "min_on_samples": list(DEFAULT_MIN_ON),
            "min_off_samples": list(DEFAULT_MIN_OFF),
        },
        "appliances": {},
        "macro": {},
    }

    grid_rows: list[dict] = []
    fig_data: dict[str, dict] = {}

    for appliance in appliances:
        meta = engine.meta[appliance]
        stats = meta["stats"]
        ckpt_threshold = float(meta["on_threshold"])
        onnx_path = resolve_onnx(engine, appliance, meta)

        y_val, x_val = load_split(appliance, "val", stats)
        y_test, x_test = load_split(appliance, "test", stats)
        pred_val = predict(engine, appliance, x_val)
        pred_test = predict(engine, appliance, x_test)

        base_cfg = baseline_config(ckpt_threshold)
        base_val = evaluate_postprocess(y_val, pred_val, base_cfg, event_tol=args.event_tol)
        base_test = evaluate_postprocess(y_test, pred_test, base_cfg, event_tol=args.event_tol)

        _, _, rows = grid_search(y_val, pred_val, ckpt_threshold, event_tol=args.event_tol)
        rows = [{"appliance": appliance, **row} for row in rows]
        grid_rows.extend(rows)

        protocol_cfgs: dict[str, PostprocessConfig] = {}
        protocol_val: dict[str, dict] = {}
        protocol_test: dict[str, dict] = {}
        for name, floor in (("argmax", None), ("recall_floor", args.min_recall)):
            row = best_from_rows(rows, floor)
            cfg = PostprocessConfig.from_dict(
                {
                    "on_threshold": row["on_threshold"],
                    "off_threshold": row["off_threshold"],
                    "min_on_samples": row["min_on_samples"],
                    "min_off_samples": row["min_off_samples"],
                }
            )
            protocol_cfgs[name] = cfg
            protocol_val[name] = evaluate_postprocess(
                y_val, pred_val, cfg, event_tol=args.event_tol
            )
            protocol_test[name] = evaluate_postprocess(
                y_test, pred_test, cfg, event_tol=args.event_tol
            )

        primary = protocol_cfgs["recall_floor"]
        primary_test = protocol_test["recall_floor"]

        thresholds = np.unique(
            np.concatenate(
                [
                    ckpt_threshold * np.linspace(0.15, 2.5, 48),
                    np.quantile(pred_test[pred_test > 0], np.linspace(0.5, 0.999, 30))
                    if np.any(pred_test > 0)
                    else np.array([ckpt_threshold]),
                ]
            ).round(3)
        )
        curve = pr_curve(y_test, pred_test, primary, thresholds, event_tol=args.event_tol)
        fig_data[appliance] = {
            "curve": curve,
            "argmax": protocol_test["argmax"],
            "recall_floor": primary_test,
        }

        acceptance = None
        if appliance == "microwave":
            acceptance = {
                "target_event_f1": MICROWAVE_TARGET_EVENT_F1,
                "recall_floor_event_f1": _r(primary_test["event_f1"]),
                "argmax_event_f1": _r(protocol_test["argmax"]["event_f1"]),
                "baseline_event_f1": _r(base_test["event_f1"]),
                "passed": bool(primary_test["event_f1"] >= MICROWAVE_TARGET_EVENT_F1),
                "goal_0_50_passed": bool(primary_test["event_f1"] >= 0.50),
            }

        summary["appliances"][appliance] = {
            "checkpoint_on_threshold": _r(ckpt_threshold, 2),
            "served": {
                "model_name": meta.get("model_name"),
                "seed": meta.get("seed"),
                "onnx": str(onnx_path.relative_to(CKPT_DIR)).replace("\\", "/"),
                "onnx_sha256": sha256_file(onnx_path),
            },
            "onnx": onnx_path.name,
            "onnx_sha256": sha256_file(onnx_path),
            "baseline": {
                "config": base_cfg.to_dict(),
                "val": _metric_block(base_val),
                "test": _metric_block(base_test),
            },
            "protocols": {
                name: {
                    "config": protocol_cfgs[name].to_dict(),
                    "val": _metric_block(protocol_val[name]),
                    "test": _metric_block(protocol_test[name]),
                }
                for name in protocol_cfgs
            },
            "delta_test": {
                "recall_floor_vs_baseline": {
                    k: _r(protocol_test["recall_floor"][k] - base_test[k]) for k in METRIC_KEYS
                },
                "argmax_vs_baseline": {
                    k: _r(protocol_test["argmax"][k] - base_test[k]) for k in METRIC_KEYS
                },
            },
            "acceptance": acceptance,
        }

        print(
            f"{appliance:16} thr={ckpt_threshold:7.1f} | "
            f"baseline F1={base_test['event_f1']:.3f} | "
            f"argmax(on={protocol_cfgs['argmax'].on_threshold:6.1f},"
            f"{protocol_cfgs['argmax'].min_on_samples}/{protocol_cfgs['argmax'].min_off_samples}) "
            f"F1={protocol_test['argmax']['event_f1']:.3f} | "
            f"recall-floor(on={primary.on_threshold:6.1f},"
            f"{primary.min_on_samples}/{primary.min_off_samples}) "
            f"F1={primary_test['event_f1']:.3f} "
            f"(P={primary_test['event_precision']:.3f} R={primary_test['event_recall']:.3f})"
            + ("  [target met]" if acceptance and acceptance["passed"] else "")
        )

    summary["macro"]["baseline_test"] = {
        k: _r(np.mean([summary["appliances"][a]["baseline"]["test"][k] for a in appliances]))
        for k in METRIC_KEYS
    }
    for name in ("argmax", "recall_floor"):
        summary["macro"][f"{name}_test"] = {
            k: _r(np.mean([summary["appliances"][a]["protocols"][name]["test"][k] for a in appliances]))
            for k in METRIC_KEYS
        }
        summary["macro"][f"{name}_delta_test"] = {
            k: _r(summary["macro"][f"{name}_test"][k] - summary["macro"]["baseline_test"][k])
            for k in METRIC_KEYS
        }

    out_dir = Path(args.out_dir) if args.out_dir else CKPT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "postprocess_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    if grid_rows:
        with (out_dir / "postprocess_grid.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(grid_rows[0].keys()))
            writer.writeheader()
            writer.writerows(grid_rows)

    curves_dir = out_dir / "pr_curves"
    curves_dir.mkdir(exist_ok=True)
    for appliance, payload in fig_data.items():
        with (curves_dir / f"{appliance}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(payload["curve"][0].keys()))
            writer.writeheader()
            writer.writerows(payload["curve"])

    print(
        f"\nmacro test eventF1: baseline {summary['macro']['baseline_test']['event_f1']:.3f} -> "
        f"argmax {summary['macro']['argmax_test']['event_f1']:.3f} "
        f"({summary['macro']['argmax_delta_test']['event_f1']:+.3f}) / "
        f"recall-floor {summary['macro']['recall_floor_test']['event_f1']:.3f} "
        f"({summary['macro']['recall_floor_delta_test']['event_f1']:+.3f})"
    )
    print(
        f"macro test MAE: baseline {summary['macro']['baseline_test']['mae_post']:.2f} -> "
        f"recall-floor {summary['macro']['recall_floor_test']['mae_post']:.2f}"
    )
    print(f"wrote {out_dir / 'postprocess_summary.json'}")

    if not args.no_figure:
        try:
            render_figure(fig_data, appliances, Path(args.figure) if args.figure else FIG_DIR / "fig_postprocess_pr.png")
        except Exception as exc:  # noqa: BLE001 - figure is optional
            print(f"figure skipped: {exc}")

    return summary


def render_figure(fig_data: dict, appliances: list[str], path: Path) -> None:
    """PR curves with both operating points marked."""
    os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".tmp" / "mpl"))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    cols = 3
    rows = (len(appliances) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 3.4 * rows), squeeze=False)
    for index, appliance in enumerate(appliances):
        ax = axes[index // cols][index % cols]
        payload = fig_data[appliance]
        curve = [c for c in payload["curve"] if c["event_recall"] > 0 or c["event_precision"] > 0]
        if curve:
            ax.plot(
                [c["event_recall"] for c in curve],
                [c["event_precision"] for c in curve],
                "-o",
                ms=2.2,
                lw=1.1,
                label="PR sweep (test)",
            )
        argmax = payload["argmax"]
        primary = payload["recall_floor"]
        ax.plot(
            [argmax["event_recall"]],
            [argmax["event_precision"]],
            "^",
            ms=8,
            color="darkorange",
            label=f"val argmax F1={argmax['event_f1']:.3f}",
        )
        ax.plot(
            [primary["event_recall"]],
            [primary["event_precision"]],
            "*",
            ms=14,
            color="crimson",
            label=f"recall-floor F1={primary['event_f1']:.3f}",
        )
        title = appliance
        if appliance == "microwave":
            title = f"{appliance} (target F1>=0.45)"
            ax.text(
                0.02,
                0.04,
                f"target 0.45: {'met' if primary['event_f1'] >= MICROWAVE_TARGET_EVENT_F1 else 'not met'}",
                transform=ax.transAxes,
                fontsize=8,
                color="crimson",
            )
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("event recall", fontsize=8)
        ax.set_ylabel("event precision", fontsize=8)
        ax.set_xlim(0, 1.02)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=0.25, lw=0.4)
        ax.legend(fontsize=6.5, loc="lower left")
    for index in range(len(appliances), rows * cols):
        axes[index // cols][index % cols].axis("off")
    fig.suptitle("Event-level PR after post-processing (UK-DALE house 1, test)", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"wrote {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--appliances", nargs="+", default=None)
    parser.add_argument("--event-tol", type=int, default=10, help="event match tolerance (samples)")
    parser.add_argument(
        "--min-recall",
        type=float,
        default=0.6,
        help="validation recall floor for the recommended protocol (default 0.6)",
    )
    parser.add_argument("--out-dir", default=None, help="default: ml/checkpoints")
    parser.add_argument("--no-figure", action="store_true")
    parser.add_argument("--figure", default=None, help="override the figure output path")
    args = parser.parse_args()
    run(args)


if __name__ == "__main__":
    main()
