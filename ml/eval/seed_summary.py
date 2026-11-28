"""Aggregate the multi-seed runs: mean ± SD and paired block-bootstrap CI.

Reads ``ml/checkpoints/seeds/seed_runs.json`` plus the per-run test predictions,
and writes ``seed_summary.json`` with:

* per (appliance, model): mean ± SD over seeds for MAE / Event F1 / State F1;
* per appliance: ΔMAE and ΔEvent F1 (attention − baseline) per seed, and a 95 %
  paired block-bootstrap interval for ΔMAE computed on the same test windows;
* macro averages over the five appliances.

Event F1 is reported as a point estimate per seed (mean ± SD) and not
bootstrapped: resampling blocks invents boundary events, the same reason
``eval/bootstrap_ci.py`` documents.

Usage (from NILM/ml):

    .venv\\Scripts\\python.exe -m eval.seed_summary
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from preprocess.config import APPLIANCES, ROOT

SEEDS_DIR = ROOT / "ml" / "checkpoints" / "seeds"
OUT = ROOT / "ml" / "checkpoints" / "seed_summary.json"
METRICS = ("mae", "event_f1", "state_f1", "sae")


def paired_block_ci(
    y_true: np.ndarray,
    y_pred_base: np.ndarray,
    y_pred_att: np.ndarray,
    block: int = 30,
    n_boot: int = 500,
    seed: int = 42,
) -> dict:
    """95 % CI of ΔMAE = MAE(attention) − MAE(baseline) on paired blocks."""
    n = len(y_true)
    starts = np.arange(0, n - block + 1, block)
    if len(starts) == 0:
        return {"mean": None, "low": None, "high": None, "n_blocks": 0}
    rng = np.random.default_rng(seed)
    values = np.empty(n_boot, dtype=np.float64)
    for index in range(n_boot):
        chosen = rng.choice(starts, size=len(starts), replace=True)
        idx = np.concatenate([np.arange(s, s + block) for s in chosen])
        base = float(np.mean(np.abs(y_true[idx] - y_pred_base[idx])))
        att = float(np.mean(np.abs(y_true[idx] - y_pred_att[idx])))
        values[index] = att - base
    return {
        "mean": float(values.mean()),
        "low": float(np.percentile(values, 2.5)),
        "high": float(np.percentile(values, 97.5)),
        "n_blocks": int(len(starts)),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(SEEDS_DIR / "seed_runs.json"))
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--block", type=int, default=30)
    parser.add_argument("--n-boot", type=int, default=500)
    args = parser.parse_args()

    runs_path = Path(args.runs)
    rows = json.loads(runs_path.read_text(encoding="utf-8"))
    seeds = sorted({row["seed"] for row in rows})
    models = sorted({row["model"] for row in rows})

    # ---- per (appliance, model): mean ± SD over seeds ----------------------
    per_appliance_model: dict[str, dict] = {}
    collapsed = [r for r in rows if r.get("collapsed")]
    rows = [r for r in rows if not r.get("collapsed")]
    if collapsed:
        print(f"excluding {len(collapsed)} collapsed run(s) from the averages:")
        for row in collapsed:
            print(f"  s{row['seed']} {row['appliance']} {row['model']} "
                  f"(pred std {row.get('pred_std')} W, peak {row.get('pred_peak')} W)")
    non_evaluable = [r for r in rows if r.get("evaluable") is False]
    rows = [r for r in rows if r.get("evaluable") is not False]
    if non_evaluable:
        print(f"excluding {len(non_evaluable)} non-evaluable run(s) from the averages:")
        for row in non_evaluable:
            print(f"  s{row['seed']} {row['appliance']} {row['model']} "
                  f"(ON ratio {row.get('on_ratio')})")
    for appliance in APPLIANCES:
        for model in models:
            subset = [r for r in rows if r["appliance"] == appliance and r["model"] == model]
            if not subset:
                continue
            entry = {"n_seeds": len(subset), "seeds": sorted(r["seed"] for r in subset)}
            for metric in METRICS:
                values = np.array([r[metric] for r in subset], dtype=np.float64)
                entry[metric] = {
                    "mean": round(float(values.mean()), 4),
                    "sd": round(float(values.std(ddof=1)), 4) if len(values) > 1 else 0.0,
                    "values": [round(float(v), 4) for v in values],
                }
            entry["on_threshold"] = [r["on_threshold"] for r in subset]
            entry["selected_epoch"] = [r["epoch"] for r in subset]
            per_appliance_model[f"{appliance}/{model}"] = entry

    # ---- per appliance: paired deltas + CI ---------------------------------
    per_appliance: dict[str, dict] = {}
    for appliance in APPLIANCES:
        pairs = {}
        for seed in seeds:
            base = next((r for r in rows if r["seed"] == seed and r["appliance"] == appliance and r["model"] == "baseline"), None)
            att = next((r for r in rows if r["seed"] == seed and r["appliance"] == appliance and r["model"] == "attention"), None)
            if base is None or att is None:
                continue
            seed_dir = runs_path.parent / f"s{seed}" / "preds"
            base_npz = seed_dir / f"{appliance}_baseline.npz"
            att_npz = seed_dir / f"{appliance}_attention.npz"
            if not base_npz.exists() or not att_npz.exists():
                continue
            y_true = np.load(base_npz)["y_true"].astype(np.float64)
            y_base = np.load(base_npz)["y_pred"].astype(np.float64)
            y_att = np.load(att_npz)["y_pred"].astype(np.float64)
            ci = paired_block_ci(y_true, y_base, y_att, args.block, args.n_boot, seed=42 + seed)
            pairs[seed] = {
                "delta_mae": round(float(att["mae"] - base["mae"]), 4),
                "delta_event_f1": round(float(att["event_f1"] - base["event_f1"]), 4),
                "delta_mae_ci95": ci,
                "baseline_mae": base["mae"],
                "attention_mae": att["mae"],
            }
        if not pairs:
            continue
        deltas = np.array([p["delta_mae"] for p in pairs.values()], dtype=np.float64)
        delta_events = np.array([p["delta_event_f1"] for p in pairs.values()], dtype=np.float64)
        base_mae = np.array([p["baseline_mae"] for p in pairs.values()], dtype=np.float64)
        att_mae = np.array([p["attention_mae"] for p in pairs.values()], dtype=np.float64)
        per_appliance[appliance] = {
            "per_seed": pairs,
            "delta_mae_mean": round(float(deltas.mean()), 4),
            "delta_mae_sd": round(float(deltas.std(ddof=1)), 4) if len(deltas) > 1 else 0.0,
            "delta_event_f1_mean": round(float(delta_events.mean()), 4),
            "reduction_pct_mean": round(float(100.0 * (1.0 - att_mae.mean() / base_mae.mean())), 2),
        }

    # ---- macro -------------------------------------------------------------
    macro: dict = {}
    if per_appliance:
        reductions = [v["reduction_pct_mean"] for v in per_appliance.values()]
        deltas = [v["delta_mae_mean"] for v in per_appliance.values()]
        delta_events = [v["delta_event_f1_mean"] for v in per_appliance.values()]
        macro = {
            "appliances": sorted(per_appliance),
            "mae_reduction_pct_mean": round(float(np.mean(reductions)), 2),
            "mae_reduction_pct_sd": round(float(np.std(reductions, ddof=1)), 2) if len(reductions) > 1 else 0.0,
            "delta_mae_mean": round(float(np.mean(deltas)), 4),
            "delta_event_f1_mean": round(float(np.mean(delta_events)), 4),
        }

    summary = {
        "runs_file": str(runs_path),
        "seeds": seeds,
        "models": models,
        "block": args.block,
        "n_boot": args.n_boot,
        "per_appliance_model": per_appliance_model,
        "per_appliance_delta": per_appliance,
        "macro": macro,
    }
    out_path = Path(args.out)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"seeds: {seeds}  models: {models}")
    print(f"\n{'appliance':16}{'baseline MAE':>14}{'attention MAE':>15}{'ΔMAE':>9}{'Δ%':>8}{'ΔEvF1':>9}")
    for appliance, entry in per_appliance.items():
        b = per_appliance_model[f"{appliance}/baseline"]["mae"]
        a = per_appliance_model[f"{appliance}/attention"]["mae"]
        print(
            f"{appliance:16}{b['mean']:>9.3f}±{b['sd']:<4.2f}{a['mean']:>9.3f}±{a['sd']:<4.2f}"
            f"{entry['delta_mae_mean']:>9.3f}{entry['reduction_pct_mean']:>8.1f}"
            f"{entry['delta_event_f1_mean']:>9.4f}"
        )
    if macro:
        print(
            f"{'MACRO':16}{'':>14}{'':>15}{macro['delta_mae_mean']:>9.3f}"
            f"{macro['mae_reduction_pct_mean']:>8.1f}{macro['delta_event_f1_mean']:>9.4f}"
        )
    print(f"\nwrote {out_path}")


if __name__ == "__main__":
    main()
