"""REDD loader: NILMTK HDF5 -> Seq2Point windows for cross-dataset experiments.

Why this exists instead of reusing the course script
----------------------------------------------------
``preprocessing/REDD/preprocess_redd.py`` (course repo) has three problems:

* it hard-codes ``meter5`` as the fridge and reads only ``meter1`` as the mains,
  although the REDD NILMTK metadata marks **two** site meters (both phases) and
  the meter map differs per building;
* it uses ``pandas.read_hdf`` (PyTables), which is not in the project venv;
* it produces ``(X, Y)`` with ``stride=1``, no chronological split, no train-only
  z-score statistics and no manifest, so it cannot feed the existing trainer.

This loader reads the metadata pickle stored in the HDF5 attributes, builds the
per-building appliance map from it, sums both mains phases, resamples 1 Hz data
to 6 s, cleans it with the same rules as UK-DALE, and writes per-appliance
``x``/``y`` windows plus a manifest.

Default protocol (``--protocol holdout``):
    train = buildings 1-4, val = building 5, test = building 6
    (building 6 has no microwave channel; the manifest records which appliance
    is evaluable in which split)

Usage:
    python -m preprocess.redd --h5 ../data/raw/redd.h5 --list
    python -m preprocess.redd --h5 ../data/raw/redd.h5
"""

from __future__ import annotations

import argparse
import json
import pickle
from datetime import datetime, timezone
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401 - registers the Blosc filter used by REDD
import numpy as np
import pandas as pd

from .cleaning import clean_power, sliding_windows
from .config import (
    ON_THRESHOLDS,
    PROCESSED_DIR,
    ROOT,
    SAMPLE_PERIOD_S,
    STRIDE_EVAL,
    STRIDE_TRAIN,
    WINDOW_SIZE,
)

# Canonical appliance names used by the UK-DALE pipeline. REDD metadata uses
# free-text "type"/"original_name" strings; map the ones we can evaluate.
REDD_TYPES = {
    "fridge": "fridge",
    "refrigerator": "fridge",
    "dish washer": "dishwasher",
    "dishwaser": "dishwasher",
    "dishwasher": "dishwasher",
    "microwave": "microwave",
    "washer dryer": "washing_machine",
    "washer_dryer": "washing_machine",
    "washing machine": "washing_machine",
}
TARGET_APPLIANCES = ["fridge", "dishwasher", "microwave", "washing_machine"]

HOLDOUT = {"train": [1, 2, 3, 4], "val": [5], "test": [6]}


def _time_unit(values: np.ndarray) -> str:
    if values.size == 0:
        return "s"
    peak = float(np.nanmax(values))
    if peak > 1e17:
        return "ns"
    if peak > 1e14:
        return "us"
    if peak > 1e11:
        return "ms"
    return "s"


def load_metadata(h5: h5py.File, building: int) -> dict:
    raw = h5[f"building{building}"].attrs["metadata"]
    if isinstance(raw, bytes):
        raw = raw.decode("latin-1")
    return pickle.loads(raw.encode("latin-1") if isinstance(raw, str) else raw)


def read_channel(h5: h5py.File, building: int, meter: int) -> pd.Series:
    path = f"building{building}/elec/meter{meter}"
    if path not in h5:
        raise KeyError(f"{path} not found")
    group = h5[path]
    if "table" not in group:
        raise KeyError(f"{path} has no table")
    table = group["table"]
    raw_time = table["index"][:]
    time_index = pd.to_datetime(raw_time.astype("int64"), unit=_time_unit(raw_time), utc=True)
    block = table["values_block_0"][:]
    values = block[:, 0] if getattr(block, "ndim", 2) > 1 else block
    series = pd.Series(np.asarray(values, dtype="float64"), index=time_index)
    return series[~series.index.duplicated(keep="last")].sort_index()


def appliance_map(meta: dict) -> dict[str, list[int]]:
    """Return canonical appliance -> list of REDD meter ids from metadata."""
    out: dict[str, list[int]] = {}
    for app in meta.get("appliances", []):
        raw_type = (app.get("type") or "").strip().lower()
        raw_name = (app.get("original_name") or "").strip().lower()
        canonical = REDD_TYPES.get(raw_type) or REDD_TYPES.get(raw_name)
        if not canonical:
            continue
        meters = [int(m) for m in (app.get("meters") or [])]
        if not meters:
            continue
        # Prefer the dedicated appliance channel(s); skip suspicious duplicate
        # channels with an "unknown" type (e.g. building1 meter19).
        if app.get("type") == "unknown":
            continue
        out.setdefault(canonical, []).extend(meters)
    # Drop duplicates while keeping order.
    return {k: list(dict.fromkeys(v)) for k, v in out.items()}


def mains_meters(meta: dict) -> list[int]:
    meters = [
        int(m)
        for m, info in (meta.get("elec_meters") or {}).items()
        if info.get("site_meter")
    ]
    return sorted(meters)


def load_building(h5: h5py.File, building: int, period_s: int) -> tuple[pd.DataFrame, dict]:
    meta = load_metadata(h5, building)
    mains = mains_meters(meta)
    if not mains:
        raise SystemExit(f"building{building}: no site meter in metadata")
    amps = appliance_map(meta)

    phases = []
    for meter in mains:
        s = read_channel(h5, building, meter)
        phases.append(clean_power(s, period_s=period_s, is_aggregate=True))
    aggregate = pd.concat(phases, axis=1).sum(axis=1, min_count=1)
    aggregate = clean_power(aggregate, period_s=period_s, is_aggregate=True)

    frame = {"aggregate": aggregate}
    for appliance in TARGET_APPLIANCES:
        if appliance not in amps:
            continue
        parts = []
        for meter in amps[appliance]:
            try:
                s = read_channel(h5, building, meter)
            except KeyError:
                continue
            parts.append(clean_power(s, period_s=period_s, is_aggregate=False))
        if not parts:
            continue
        total = pd.concat(parts, axis=1).sum(axis=1, min_count=1)
        frame[appliance] = total
    df = pd.DataFrame(frame).sort_index()
    df = df.reindex(aggregate.index)
    for col in df.columns:
        if col != "aggregate":
            df[col] = df[col].ffill(limit=period_s * 60).fillna(0.0).clip(lower=0.0)
    df = df.dropna(subset=["aggregate"])
    info = {
        "building": building,
        "mains_meters": mains,
        "appliances": {a: amps[a] for a in TARGET_APPLIANCES if a in amps},
        "samples": int(len(df)),
        "start": df.index[0].isoformat() if len(df) else None,
        "end": df.index[-1].isoformat() if len(df) else None,
        "aggregate_mean_w": float(df["aggregate"].mean()) if len(df) else 0.0,
    }
    return df, info


def windows_for_building(df: pd.DataFrame, appliance: str, stride: int) -> tuple[np.ndarray, np.ndarray]:
    x, y = sliding_windows(
        df["aggregate"].to_numpy(dtype=np.float32),
        df[appliance].to_numpy(dtype=np.float32),
        WINDOW_SIZE,
        stride,
    )
    return x, y


def build_protocol(
    h5_path: Path,
    period_s: int,
    stride_train: int,
    stride_eval: int,
    out_dir: Path,
    protocol: str = "holdout",
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    split_buildings = HOLDOUT if protocol == "holdout" else HOLDOUT
    data: dict[int, tuple[pd.DataFrame, dict]] = {}
    with h5py.File(h5_path, "r") as h5:
        buildings = sorted(int(k.replace("building", "")) for k in h5.keys() if k.startswith("building"))
        for b in buildings:
            print(f"loading building{b} ...", flush=True)
            df, info = load_building(h5, b, period_s)
            data[b] = (df, info)
            print(f"  samples={info['samples']:,} apps={list(df.columns[1:])} mean={info['aggregate_mean_w']:.1f} W")

    train_dfs = [data[b][0] for b in split_buildings["train"] if b in data]
    train_apps = {a for df in train_dfs for a in df.columns if a != "aggregate"}
    if not train_dfs or not train_apps:
        raise SystemExit("no REDD training data")

    agg_train = np.concatenate([df["aggregate"].to_numpy(dtype=np.float32) for df in train_dfs])
    agg_mean = float(agg_train.mean())
    agg_std = float(agg_train.std() + 1e-6)
    y_stats = {}
    for appliance in sorted(train_apps):
        values = np.concatenate(
            [df[appliance].to_numpy(dtype=np.float32) for df in train_dfs if appliance in df]
        )
        y_stats[appliance] = (float(values.mean()), float(values.std() + 1e-6))

    manifest = {
        "dataset": "redd_cross_building",
        "source": "REDD NILMTK HDF5 (Kolter & Johnson, 2011), CC BY 4.0",
        "protocol": protocol,
        "split_buildings": split_buildings,
        "window_size": WINDOW_SIZE,
        "sample_period_s": period_s,
        "stride": {"train": stride_train, "eval": stride_eval},
        "aggregate_stats": {"mean": agg_mean, "std": agg_std},
        "appliances": sorted(train_apps),
        "buildings": {str(b): data[b][1] for b in sorted(data)},
        "stats": {a: {"y_mean": y_stats[a][0], "y_std": y_stats[a][1]} for a in y_stats},
        "files": {},
        "window_counts": {},
        "positive_ratios": {},
        "evaluable_appliances": {},
        "notes": [
            "Both site meters are summed as the aggregate (REDD has two mains phases).",
            f"test building {split_buildings['test']} has no microwave channel; the manifest lists evaluable appliances per split.",
            "No train/val/test window shuffling; windows from a building are contiguous.",
        ],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    for split, buildings in split_buildings.items():
        stride = stride_train if split == "train" else stride_eval
        evaluable = sorted(
            {a for b in buildings if b in data for a in data[b][0].columns if a != "aggregate"}
        )
        manifest["evaluable_appliances"][split] = evaluable
        for appliance in sorted(train_apps):
            xs, ys = [], []
            used = []
            for b in buildings:
                if b not in data or appliance not in data[b][0].columns:
                    continue
                x, y = windows_for_building(data[b][0], appliance, stride)
                if len(y) == 0:
                    continue
                xs.append(x)
                ys.append(y)
                used.append(b)
            if not xs:
                continue
            x = np.concatenate(xs)
            y = np.concatenate(ys)
            xn = ((x - agg_mean) / agg_std).astype(np.float16)
            ym, ysd = y_stats[appliance]
            yn = ((y - ym) / ysd).astype(np.float32)
            path = out_dir / f"{manifest['dataset']}_{appliance}_{split}.h5"
            with h5py.File(path, "w") as f:
                f.create_dataset("x", data=xn, compression="gzip", compression_opts=4)
                f.create_dataset("y", data=yn, compression="gzip", compression_opts=4)
            manifest["files"].setdefault(appliance, {})[split] = str(path.relative_to(ROOT)).replace("\\", "/")
            manifest["window_counts"].setdefault(appliance, {})[split] = int(len(y))
            threshold = ON_THRESHOLDS.get(appliance, 50.0)
            manifest["positive_ratios"].setdefault(appliance, {})[split] = float(np.mean(y > threshold))
            print(f"  {split}/{appliance}: windows={len(y):,} buildings={used}")

    manifest_path = out_dir / "redd_dataset_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"manifest -> {manifest_path}")
    return manifest


def list_mapping(h5_path: Path) -> None:
    with h5py.File(h5_path, "r") as h5:
        for b in sorted(int(k.replace("building", "")) for k in h5.keys() if k.startswith("building")):
            meta = load_metadata(h5, b)
            print(f"building{b}: mains={mains_meters(meta)} appliances={appliance_map(meta)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build REDD Seq2Point windows")
    parser.add_argument("--h5", type=Path, default=ROOT / "data/raw/redd.h5")
    parser.add_argument("--out", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--period", type=int, default=SAMPLE_PERIOD_S)
    parser.add_argument("--stride-train", type=int, default=STRIDE_TRAIN)
    parser.add_argument("--stride-eval", type=int, default=STRIDE_EVAL)
    parser.add_argument("--protocol", choices=["holdout"], default="holdout")
    parser.add_argument("--list", action="store_true", help="Only print the metadata-derived map")
    args = parser.parse_args()

    if not args.h5.exists():
        raise SystemExit(f"missing {args.h5}")
    if args.list:
        list_mapping(args.h5)
        return
    print(f"REDD {args.h5} period={args.period}s protocol={args.protocol}")
    manifest = build_protocol(
        args.h5,
        period_s=args.period,
        stride_train=args.stride_train,
        stride_eval=args.stride_eval,
        out_dir=args.out,
        protocol=args.protocol,
    )
    print(json.dumps({k: manifest[k] for k in ("evaluable_appliances", "window_counts")}, indent=2))


if __name__ == "__main__":
    main()
