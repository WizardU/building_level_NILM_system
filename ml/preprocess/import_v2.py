"""Import the v2 preprocessing output into the project's HDF5 window format.

The v2 scripts (``preprocessing/*/preprocess_*_v2.py``) emit ``.npz`` arrays:
``X`` already z-scored on the aggregate, ``Y`` in **raw watts**, plus a stats
JSON holding the aggregate mean/std used for that normalisation. The rest of
this repository (training, evaluation, ONNX export, serving) expects the
``data/processed/*.h5`` layout with a ``dataset_manifest.json`` whose ``stats``
carry ``agg_mean``/``agg_std``/``y_mean``/``y_std``.

This importer bridges the two: it writes the same HDF5 layout and a manifest
with the v2 statistics, computing the appliance target statistics from the
training split (never from val/test).

Usage (from NILM/ml):

    # full import of all five appliances (~5.5 GB with float16 windows)
    .venv\\Scripts\\python.exe -m preprocess.import_v2

    # smoke import: first 20k/2k/2k windows of each split
    .venv\\Scripts\\python.exe -m preprocess.import_v2 --limit 20000 --appliances fridge
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import h5py
import numpy as np

from preprocess.config import APPLIANCES, PROCESSED_DIR, ROOT, SAMPLE_PERIOD_S, WINDOW_SIZE

V2_SRC = ROOT.parent / "preprocessing" / "UKDALE" / "ukdale_processed_data"


def _load_appliance(src: Path, appliance: str) -> tuple[dict[str, np.ndarray], dict]:
    npz = src / f"ukdale_building1_{appliance}.npz"
    stats = src / f"ukdale_building1_{appliance}_stats.json"
    if not npz.exists() or not stats.exists():
        raise SystemExit(f"missing {npz.name} or {stats.name} in {src}")
    data = np.load(npz)
    arrays = {split: (data[f"X_{split}"], data[f"Y_{split}"]) for split in ("train", "val", "test")}
    return arrays, json.loads(stats.read_text(encoding="utf-8"))


def import_appliance(
    src: Path,
    out_dir: Path,
    name: str,
    appliance: str,
    *,
    limit: int | None,
    dtype: str,
) -> dict:
    arrays, stats = _load_appliance(src, appliance)
    x_train, y_train = arrays["train"]
    y_mean = float(np.mean(y_train[: limit or len(y_train)]))
    y_std = float(np.std(y_train[: limit or len(y_train)]))
    y_std = max(y_std, 1e-6)
    threshold = float(stats["on_threshold_w"])

    entry = {"files": {}, "window_counts": {}, "positive_ratios": {}}
    for split, (x, y) in arrays.items():
        if limit:
            x = x[:limit]
            y = y[:limit]
        y_norm = ((y - y_mean) / y_std).astype(np.float32)
        path = out_dir / f"{name}_{appliance}_{split}.h5"
        with h5py.File(path, "w") as handle:
            handle.create_dataset("x", data=x.astype(dtype), compression="gzip", compression_opts=4)
            handle.create_dataset("y", data=y_norm, compression="gzip", compression_opts=4)
        entry["files"][split] = str(path.relative_to(ROOT)).replace("\\", "/")
        entry["window_counts"][split] = int(len(y))
        entry["positive_ratios"][split] = float(np.mean(y >= threshold)) if len(y) else 0.0
        print(
            f"  {appliance:16}{split:6} {len(y):8d} windows  "
            f"on-ratio {entry['positive_ratios'][split]*100:5.2f}%  -> {path.name}"
        )

    entry["stats"] = {
        "agg_mean": float(stats["train_mean"]),
        "agg_std": float(stats["train_std"]),
        "y_mean": y_mean,
        "y_std": y_std,
    }
    entry["on_threshold"] = threshold
    entry["source_npz"] = str((src / f"ukdale_building1_{appliance}.npz").relative_to(ROOT.parent)).replace("\\", "/")
    return entry


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", default=str(V2_SRC))
    parser.add_argument("--out-dir", default=str(PROCESSED_DIR))
    parser.add_argument("--name", default="ukdale_house1_v2")
    parser.add_argument("--appliances", nargs="+", default=APPLIANCES)
    parser.add_argument("--limit", type=int, default=None, help="keep only the first N windows per split")
    parser.add_argument("--dtype", default="float16", choices=["float16", "float32"])
    args = parser.parse_args()

    src = Path(args.src)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"importing {args.appliances} from {src}")
    print(f"limit per split: {args.limit or 'none'}   x dtype: {args.dtype}")

    manifest = {
        "dataset": args.name,
        "source": "preprocessing/UKDALE/preprocess_ukdale_v2.py (chronological 70/15/15, stride 16/599)",
        "window_size": WINDOW_SIZE,
        "sample_period_s": SAMPLE_PERIOD_S,
        "appliances": list(args.appliances),
        "split_protocol": "chronological, computed upstream by the v2 script; z-score fitted on train only",
        "stats": {},
        "files": {},
        "window_counts": {},
        "positive_ratios": {},
        "on_thresholds": {},
        "limit_per_split": args.limit,
        "x_dtype": args.dtype,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    for appliance in args.appliances:
        entry = import_appliance(src, out_dir, args.name, appliance, limit=args.limit, dtype=args.dtype)
        manifest["stats"][appliance] = entry["stats"]
        manifest["files"][appliance] = entry["files"]
        manifest["window_counts"][appliance] = entry["window_counts"]
        manifest["positive_ratios"][appliance] = entry["positive_ratios"]
        manifest["on_thresholds"][appliance] = entry["on_threshold"]
        manifest.setdefault("sources", {})[appliance] = entry["source_npz"]

    # never collide with the project's own dataset_manifest.json
    manifest_path = out_dir / f"dataset_manifest_{args.name}.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total = sum(sum(counts.values()) for counts in manifest["window_counts"].values())
    print(f"\n{total} windows across {len(args.appliances)} appliances -> {manifest_path}")
    print("train the v2 pipeline with:  python -m train.train_seeds --data-manifest <that file>")


if __name__ == "__main__":
    main()
