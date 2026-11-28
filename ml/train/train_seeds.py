"""Train every appliance × model × seed with a deterministic checkpoint rule.

This is the P1-1 harness from docs/PLAN_AND_RISKS.md（§B 改进目标）: it never writes to the frozen
``ml/checkpoints`` demo weights, keeps each seed in its own directory
(``ml/checkpoints/seeds/s{seed}/``) and records, for every run, the test
predictions so ``eval.seed_summary`` can build paired confidence intervals.

Usage (from NILM/ml):

    .venv\\Scripts\\python.exe -m train.train_seeds --seeds 7 17 42 \\
        --models baseline attention --epochs 8 --select-on mae

Selection rule defaults to ``mae`` (lowest validation MAE subject to a 95 %
Event-F1 floor), see REPRODUCIBILITY_FINDING.md for why the historical
"best Event F1" rule is unstable.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from eval.evaluate import predict_split
from preprocess.config import APPLIANCES, ROOT
from train.metrics import evaluate_all
from train.train_one import train

SEEDS_DIR = ROOT / "ml" / "checkpoints" / "seeds"


def is_collapsed(y_true, y_pred, *, min_std: float = 1.0, min_peak_ratio: float = 0.10) -> bool:
    """Detect a run that collapsed to (near) constant output.

    MSE on a 0.6 %-ON appliance has a trivial "predict the mean" optimum, and at
    900 k windows several seeds fall into it. A collapsed run has almost no
    prediction variance, or a peak far below the target's peak — either way its
    MAE is meaningless for comparison and it must not enter an average.
    """
    import numpy as _np

    y_true = _np.asarray(y_true, dtype=_np.float64)
    y_pred = _np.asarray(y_pred, dtype=_np.float64)
    if float(_np.std(y_pred)) < min_std:
        return True
    true_peak = float(_np.max(y_true)) if y_true.size else 0.0
    pred_peak = float(_np.max(y_pred)) if y_pred.size else 0.0
    return bool(true_peak > 0 and pred_peak < min_peak_ratio * true_peak)


def run_one(
    appliance: str,
    model: str,
    seed: int,
    epochs: int,
    select_on: str,
    f1_floor: float,
    device: str,
    out_dir: Path,
    swa_k: int = 0,
    data_manifest: str | None = None,
    width: int = 1,
    loss: str = "mse",
    pos_weight: float = 10.0,
) -> dict:
    import train.train_one as train_one

    train_one.CKPT_DIR = out_dir
    if data_manifest:
        train_one.MANIFEST_PATH = Path(data_manifest)
    started = time.perf_counter()
    result = train(
        appliance,
        model_name=model,
        epochs=epochs,
        seed=seed,
        use_weighted_huber=(loss == "weighted_huber"),
        loss_name=loss,
        pos_weight=pos_weight,
        device_name=device,
        run_name=f"{appliance}_{model}",
        select_on=select_on,
        f1_floor=f1_floor,
        swa_k=swa_k,
        width=width,
    )
    elapsed = time.perf_counter() - started

    checkpoint = torch.load(result["checkpoint"], map_location="cpu", weights_only=False)
    y_true, y_pred = predict_split(checkpoint, "test", manifest_path=data_manifest)
    threshold = float(checkpoint["on_threshold"])
    metrics = evaluate_all(y_true, y_pred, threshold)

    preds_dir = out_dir / "preds"
    preds_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        preds_dir / f"{appliance}_{model}.npz",
        y_true=y_true.astype(np.float32),
        y_pred=y_pred.astype(np.float32),
        threshold=np.array([threshold], dtype=np.float32),
    )

    row = {
        "seed": seed,
        "appliance": appliance,
        "model": model,
        "loss": loss,
        "select_on": select_on,
        "epoch": int(checkpoint.get("epoch", -1)),
        "on_threshold": round(threshold, 2),
        "mae": round(float(metrics["mae"]), 4),
        "rmse": round(float(metrics["rmse"]), 4),
        "sae": round(float(metrics["sae"]), 4),
        "state_f1": round(float(metrics["state_f1"]), 4),
        "event_f1": round(float(metrics["event_f1"]), 4),
        "event_precision": round(float(metrics["event_precision"]), 4),
        "event_recall": round(float(metrics["event_recall"]), 4),
        "samples": int(len(y_true)),
        "seconds": round(elapsed, 1),
        "checkpoint": str(result["checkpoint"]),
        "width": int(width),
        "collapsed": is_collapsed(y_true, y_pred),
        "pred_std": round(float(np.std(y_pred)), 3),
        "pred_peak": round(float(np.max(y_pred)), 2),
    }
    if row["collapsed"]:
        print(
            f"[s{seed}|{appliance}|{model}] WARNING collapsed run "
            f"(pred std {row['pred_std']:.2f} W, peak {row['pred_peak']:.0f} W) — excluded from averages",
            flush=True,
        )
    print(
        f"[s{seed}|{appliance}|{model}] test mae={row['mae']:.2f} event_f1={row['event_f1']:.3f} "
        f"state_f1={row['state_f1']:.3f} thr={row['on_threshold']:.1f} ({elapsed:.0f}s)",
        flush=True,
    )
    return row


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", nargs="+", type=int, default=[7, 17, 42])
    parser.add_argument("--models", nargs="+", default=["baseline", "attention"])
    parser.add_argument("--appliances", nargs="+", default=APPLIANCES)
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--select-on", default="mae", choices=["f1", "mae", "last"])
    parser.add_argument("--f1-floor", type=float, default=0.95)
    parser.add_argument("--swa-k", type=int, default=0, help="average the last k epochs as an extra candidate")
    parser.add_argument(
        "--loss",
        default="mse",
        choices=["mse", "weighted_huber", "weighted_mse"],
        help="training objective (proposal O4 ablation axis)",
    )
    parser.add_argument("--pos-weight", type=float, default=10.0)
    parser.add_argument(
        "--width",
        type=int,
        default=1,
        help="channel multiplier for the attention model (1 = the shipped architecture)",
    )
    parser.add_argument(
        "--data-manifest",
        default=None,
        help="alternative dataset manifest (e.g. the v2 full-history import)",
    )
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--out", default=str(SEEDS_DIR))
    args = parser.parse_args()

    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    started = time.perf_counter()

    for seed in args.seeds:
        seed_dir = out_root / f"s{seed}"
        seed_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n===== seed {seed} -> {seed_dir} =====", flush=True)
        for model in args.models:
            for appliance in args.appliances:
                rows.append(
                    run_one(
                        appliance, model, seed, args.epochs,
                        args.select_on, args.f1_floor, args.device, seed_dir, args.swa_k,
                        args.data_manifest, args.width, args.loss, args.pos_weight,
                    )
                )
        (out_root / f"seed_runs_s{seed}.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    (out_root / "seed_runs.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    total = time.perf_counter() - started
    print(f"\n{len(rows)} runs in {total/60:.1f} min -> {out_root / 'seed_runs.json'}")
    print(f"selection rule: {args.select_on} (f1 floor {args.f1_floor})")


if __name__ == "__main__":
    main()
