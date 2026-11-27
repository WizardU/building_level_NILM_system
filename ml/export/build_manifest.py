"""Build the serving manifest from the validated multi-seed runs (P1-5 / P3-5).

For each appliance it picks the model that won on *validation* MAE in the
SWA(3) 3-seed experiment, picks the seed with the best validation MAE for that
model, exports the checkpoint to ONNX (with the project's parity check) and
writes ``ml/checkpoints/model_manifest.json``.

The manifest is the single source of truth for serving: ``inference.engine``
loads exactly the ONNX it names (per appliance), and the backend reports the
per-appliance choice on ``/readyz`` and ``/disaggregation/models``.

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe -m export.build_manifest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import torch

from export.export_onnx import export_one
from preprocess.config import APPLIANCES, ROOT

CKPT_DIR = ROOT / "ml" / "checkpoints"
SEEDS_DIR = CKPT_DIR / "seeds_swa3"
SERVING_DIR = CKPT_DIR / "serving"
MANIFEST = CKPT_DIR / "model_manifest.json"
#: evidence produced by ``eval.postprocess_report`` against the *serving* ONNX
POSTPROCESS = CKPT_DIR / "postprocess_serving" / "postprocess_summary.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", default=str(SEEDS_DIR / "seed_runs.json"))
    parser.add_argument("--source", default=str(SEEDS_DIR), help="checkpoint directory of the seed batch")
    parser.add_argument("--out", default=str(SERVING_DIR))
    parser.add_argument("--manifest", default=str(MANIFEST))
    args = parser.parse_args()

    source_dir = Path(args.source)
    runs = json.loads(Path(args.runs).read_text(encoding="utf-8"))
    rows = {(r["seed"], r["appliance"], r["model"]): r for r in runs}
    seeds = sorted({r["seed"] for r in runs})
    serving = Path(args.out)
    serving.mkdir(parents=True, exist_ok=True)

    postprocess = {}
    if POSTPROCESS.exists():
        summary = json.loads(POSTPROCESS.read_text(encoding="utf-8"))
        postprocess = {
            appliance: entry["protocols"]["recall_floor"]["config"]
            for appliance, entry in summary.get("appliances", {}).items()
        }

    entries: dict[str, dict] = {}
    for appliance in APPLIANCES:
        # 1) which model won on validation MAE (recorded in the checkpoint metrics)
        candidates = []
        for seed in seeds:
            for model in ("baseline", "attention"):
                checkpoint_path = source_dir / f"s{seed}" / f"{appliance}_{model}.pt"
                if not checkpoint_path.exists():
                    continue
                checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
                val_mae = float(checkpoint["metrics"]["mae"])
                candidates.append((val_mae, seed, model, checkpoint_path, checkpoint))
        if not candidates:
            print(f"!! no checkpoints for {appliance}, skipping")
            continue
        candidates.sort(key=lambda item: item[0])
        best_model_per_seed = {}
        for val_mae, seed, model, path, checkpoint in candidates:
            best_model_per_seed.setdefault(seed, (val_mae, model, path, checkpoint))
        # model chosen by the appliance-level winner (majority of seeds agrees)
        winner_counts: dict[str, int] = {}
        for seed, (val_mae, model, path, checkpoint) in best_model_per_seed.items():
            winner_counts[model] = winner_counts.get(model, 0) + 1
        model_choice = max(winner_counts, key=winner_counts.get)
        pool = [(v, s, m, p, c) for v, s, m, p, c in candidates if m == model_choice]
        pool.sort(key=lambda item: (item[0], item[1]))
        val_mae, seed, model, checkpoint_path, checkpoint = pool[0]

        # 2) export with parity check into the serving directory
        staged_pt = serving / f"{appliance}_{model}_s{seed}.pt"
        shutil.copy2(checkpoint_path, staged_pt)
        onnx_path = export_one(staged_pt)
        metadata_path = staged_pt.with_suffix(".json")
        staged_pt.unlink(missing_ok=True)

        row = rows[(seed, appliance, model)]
        entries[appliance] = {
            "model_name": model,
            "seed": seed,
            "onnx": str(onnx_path.relative_to(CKPT_DIR)).replace("\\", "/"),
            "metadata": str(metadata_path.relative_to(CKPT_DIR)).replace("\\", "/"),
            "onnx_sha256": sha256(onnx_path),
            "stats": checkpoint["stats"],
            "window_size": int(checkpoint.get("window_size", 599)),
            "sample_period_s": int(checkpoint.get("sample_period_s", 6)),
            "dataset": checkpoint.get("dataset", ""),
            "on_threshold": float(checkpoint["on_threshold"]),
            "selected_epoch": int(checkpoint.get("epoch", -1)),
            "validation": {
                "mae": round(float(checkpoint["metrics"]["mae"]), 4),
                "event_f1": round(float(checkpoint["metrics"].get("event_f1", 0.0)), 4),
            },
            "test": {
                "mae": row.get("mae"),
                "event_f1": row.get("event_f1"),
                "state_f1": row.get("state_f1"),
            },
            "postprocess_reference": {
                "source": "ml/checkpoints/postprocess_summary.json",
                "stale": True,
                "note": (
                    "tuned on the pre-SWA attention ONNX; re-run eval.postprocess_report against "
                    "these serving models before applying any post-processing"
                ),
                "config": postprocess.get(appliance),
            },
            "selection": {
                "protocol": "validation MAE with a 95% Event-F1 floor",
                "swa_k": 3,
                "seeds": seeds,
                "note": "model per appliance chosen on validation; seed = best validation MAE",
            },
        }
        print(
            f"{appliance:17} -> {model:9} s{seed}  val MAE {val_mae:6.2f}  test MAE {row['mae']:6.2f}  "
            f"event F1 {row['event_f1']:.3f}  {onnx_path.name}"
        )

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_runs": str(Path(args.runs).relative_to(ROOT)).replace("\\", "/"),
        "protocol": {
            "checkpoint_selection": "validation MAE, subject to >= 95% of the best validation Event F1",
            "swa_k": 3,
            "seeds": seeds,
            "routing": "per appliance: whichever model wins on validation MAE",
            "threshold": "calibrated on the validation split only",
        },
        "appliances": entries,
    }
    manifest_path = Path(args.manifest)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nwrote {manifest_path} ({len(entries)} appliances)")


if __name__ == "__main__":
    main()
