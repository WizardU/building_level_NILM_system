"""PLAID appliance-identification dataset builder (PLAID 2017 + 2014 metadata).

Input layout (the release downloaded here):

    data/raw/plaid/
      meta_2014.json
      meta_2017.json
      2017/2017/<id>.csv      # two columns, no header: current [A], voltage [V], 30 kHz

Why this loader exists instead of reusing the course script
-----------------------------------------------------------
``preprocessing/PLAID/preprocess_plaid.py`` (course repo, feat/data-preprocessing):
  * reads only ``meta_2017.json`` -> uses 719 of the 1793 CSV records (40%);
  * crops the *first* 3000 samples, while the switch-on transient of these
    records sits around 30-40% of the record (see manifest ``event_position``),
    so the crop mostly contains idle/steady-state samples;
  * uses a random record-level split, which leaks appliance models/brands
    between train and test.

This loader fixes those three issues:
  * merges ``meta_2014.json`` and ``meta_2017.json`` by record id;
  * centres a fixed window on the largest smoothed |dI/dt| (switch-on edge);
  * holds out whole ``(type, brand, model_number)`` groups for PLAID-2017 so
    no appliance model appears in both train and test.

Outputs (git-ignored, under ``data/processed/plaid/``):
  plaid_2017_grouped.npz     X_train/val/test (N, 2, window), y, groups, record_ids
  plaid_2014_random.npz      optional secondary corpus (no model ids -> random split)
  label_mapping.json
  manifest_plaid.json

Usage:
    python -m preprocess.plaid --window 8192
    python -m preprocess.plaid --include-2014      # add the 2014 corpus (secondary)
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from preprocess.config import PROCESSED_DIR, RAW_DIR

PLAID_DIR = RAW_DIR / "plaid"
OUT_DIR = PROCESSED_DIR / "plaid"

WINDOW = 8192  # 0.27 s at 30 kHz: transient plus a little steady state on both sides
EVENT_SMOOTH = 32  # samples, suppresses single-sample noise in dI/dt
SEED = 42


def load_meta() -> dict[str, dict]:
    """Merge 2014 + 2017 metadata by record id (ids do not overlap)."""
    by_id: dict[str, dict] = {}
    for name in ("meta_2014.json", "meta_2017.json"):
        path = PLAID_DIR / name
        if not path.exists():
            print(f"[warn] missing {path}")
            continue
        for item in json.loads(path.read_text(encoding="utf-8")):
            rec_id = str(item["id"])
            meta = item.get("meta", {})
            appliance = meta.get("appliance", {}) or {}
            header = meta.get("header", {}) or {}
            by_id[rec_id] = {
                "id": rec_id,
                "source": name,
                "type": (appliance.get("type") or "").strip(),
                "brand": (appliance.get("brand") or "").strip(),
                "model": (appliance.get("model_number") or "").strip(),
                "wattage": (appliance.get("wattage") or "").strip(),
                "status": (appliance.get("status") or "").strip(),
                "sampling_frequency": (header.get("sampling_frequency") or "").strip(),
                "location": (meta.get("location") or "").strip(),
            }
    return by_id


def group_key(rec: dict) -> str:
    """Model-level group; 2014 records have no brand/model ids, so they group by type only."""
    group = f"{rec['type']}||{rec['brand']}||{rec['model']}"
    return group


def read_csv(path: Path) -> np.ndarray | None:
    """Return (2, n) current/voltage or None if unreadable."""
    try:
        df = pd.read_csv(path, header=None, usecols=[0, 1], dtype=np.float32)
    except (ValueError, pd.errors.EmptyDataError, pd.errors.ParserError):
        try:
            df = pd.read_csv(path, header=0, usecols=[0, 1], dtype=np.float32)
        except Exception:  # noqa: BLE001 - one broken record must not stop the run
            return None
    arr = df.to_numpy(dtype=np.float32)
    arr = arr[np.isfinite(arr).all(axis=1)]
    if arr.shape[0] < 64:
        return None
    return arr.T  # (2, n)


def event_index(current: np.ndarray) -> int:
    """Index of the switch-on edge: max of smoothed |dI/dt|."""
    diff = np.abs(np.diff(current, prepend=current[0]))
    if len(diff) <= EVENT_SMOOTH:
        return int(np.argmax(diff)) if len(diff) else len(current) // 2
    kernel = np.ones(EVENT_SMOOTH, dtype=np.float32) / EVENT_SMOOTH
    smooth = np.convolve(diff, kernel, mode="same")
    return int(np.argmax(smooth))


def take_window(arr: np.ndarray, centre: int, window: int) -> np.ndarray:
    """Edge-padded fixed window centred on `centre`."""
    half = window // 2
    start = centre - half
    end = start + window
    pad_left = max(0, -start)
    pad_right = max(0, end - arr.shape[1])
    if pad_left or pad_right:
        arr = np.pad(arr, ((0, 0), (pad_left, pad_right)), mode="edge")
        start += pad_left
    return arr[:, start : start + window]


def zscore_per_record(x: np.ndarray) -> np.ndarray:
    mean = x.mean(axis=1, keepdims=True)
    std = x.std(axis=1, keepdims=True)
    return (x - mean) / (std + 1e-6)


def grouped_split(records: list[dict], seed: int) -> tuple[list[dict], list[dict], list[dict]]:
    """Hold out whole model groups; keep every type represented in train when possible."""
    by_type: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for rec in records:
        by_type[rec["type"]][group_key(rec)].append(rec)

    rng = np.random.default_rng(seed)
    train, val, test = [], [], []
    for label, groups in sorted(by_type.items()):
        keys = sorted(groups)
        rng.shuffle(keys)
        n = len(keys)
        n_test = max(1, round(0.2 * n)) if n >= 3 else 0
        n_val = max(1, round(0.15 * n)) if n >= 4 else 0
        # Keep at least one group for training.
        if n_test + n_val >= n:
            n_val = 0
            n_test = max(0, n - 1)
        test_keys = keys[:n_test]
        val_keys = keys[n_test : n_test + n_val]
        train_keys = keys[n_test + n_val :]
        if not train_keys:
            train_keys, test_keys = keys[:1], []
        for k in train_keys:
            train.extend(groups[k])
        for k in val_keys:
            val.extend(groups[k])
        for k in test_keys:
            test.extend(groups[k])

    # If the tiny debug slice left a split empty, move one group where possible.
    def _ensure(split: list[dict], other: list[dict]) -> None:
        if split or not other:
            return
        # Move the first record's group from `other` into `split` only if that
        # group has at least one other record left in `other`.
        key = group_key(other[0])
        moved = [r for r in other if group_key(r) == key]
        if len(moved) < len(other):
            for r in moved:
                other.remove(r)
                split.append(r)

    if not test:
        _ensure(test, train)
    if not val and test:
        _ensure(val, train)
    return train, val, test


def random_split(records: list[dict], seed: int) -> tuple[list[dict], list[dict], list[dict]]:
    """Record-level stratified split (secondary corpus only; documented leakage caveat)."""
    rng = np.random.default_rng(seed)
    by_type: dict[str, list[dict]] = defaultdict(list)
    for rec in records:
        by_type[rec["type"]].append(rec)
    train, val, test = [], [], []
    for label, recs in sorted(by_type.items()):
        idx = rng.permutation(len(recs))
        recs = [recs[i] for i in idx]
        n = len(recs)
        n_test = max(1, round(0.15 * n)) if n >= 3 else 0
        n_val = max(1, round(0.15 * n)) if n >= 3 else 0
        if n_test + n_val >= n:
            n_val = 0
            n_test = max(0, n - 1)
        test.extend(recs[:n_test])
        val.extend(recs[n_test : n_test + n_val])
        train.extend(recs[n_test + n_val :])
    return train, val, test


def build(records: list[dict], window: int, label_map: dict[str, int]) -> tuple:
    """Load records into (X, y, groups, ids) plus event-position statistics."""
    if not records:
        return (
            np.empty((0, 2, window), dtype=np.float32),
            np.empty((0,), dtype=np.int64),
            np.empty((0,), dtype=str),
            np.empty((0,), dtype=str),
            {
                "records_loaded": 0,
                "records_skipped": 0,
                "record_length_median": 0,
                "event_position_median": 0.0,
                "event_position_p10": 0.0,
                "event_position_p90": 0.0,
                "event_within_first_3000_share": 0.0,
            },
        )
    xs, ys, groups, ids = [], [], [], []
    fractions: list[float] = []
    lengths: list[int] = []
    first3000_hits = 0
    skipped = 0
    for rec in records:
        path = PLAID_DIR / "2017" / "2017" / f"{rec['id']}.csv"
        if not path.exists():
            skipped += 1
            continue
        arr = read_csv(path)
        if arr is None:
            skipped += 1
            continue
        centre = event_index(arr[0])
        n = arr.shape[1]
        fractions.append(centre / max(1, n - 1))
        lengths.append(n)
        first3000_hits += int(centre < 3000)
        x = take_window(arr, centre, window)
        xs.append(zscore_per_record(x))
        ys.append(label_map[rec["type"]])
        groups.append(group_key(rec))
        ids.append(rec["id"])
    if skipped:
        print(f"[warn] skipped {skipped} unreadable/missing records")
    if not xs:
        raise SystemExit("No PLAID records could be loaded")
    stats = {
        "records_loaded": len(xs),
        "records_skipped": skipped,
        "record_length_median": int(np.median(lengths)),
        "event_position_median": round(float(np.median(fractions)), 4),
        "event_position_p10": round(float(np.percentile(fractions, 10)), 4),
        "event_position_p90": round(float(np.percentile(fractions, 90)), 4),
        "event_within_first_3000_share": round(first3000_hits / len(xs), 4),
    }
    return (
        np.stack(xs).astype(np.float32),
        np.asarray(ys, dtype=np.int64),
        np.asarray(groups, dtype=str),
        np.asarray(ids, dtype=str),
        stats,
    )


def save_split(path: Path, splits: dict[str, tuple]) -> None:
    arrays: dict[str, np.ndarray] = {}
    for split, (x, y, g, i) in splits.items():
        arrays[f"X_{split}"] = x
        arrays[f"y_{split}"] = y
        arrays[f"groups_{split}"] = g
        arrays[f"ids_{split}"] = i
    np.savez_compressed(path, **arrays)


def describe(records: list[dict]) -> dict:
    types = Counter(r["type"] for r in records)
    groups = Counter(group_key(r) for r in records)
    return {
        "records": len(records),
        "types": dict(sorted(types.items())),
        "groups": len(groups),
        "groups_with_at_least_2_records": sum(1 for v in groups.values() if v >= 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--window", type=int, default=WINDOW)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--include-2014", action="store_true", help="Also build the 2014 random-split corpus")
    parser.add_argument("--limit", type=int, default=0, help="Debug: use at most N 2017 records")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta = load_meta()
    recs_2017 = [r for r in meta.values() if r["source"] == "meta_2017.json"]
    recs_2014 = [r for r in meta.values() if r["source"] == "meta_2014.json"]
    if args.limit:
        recs_2017 = recs_2017[: args.limit]
    print(f"metadata: 2017={len(recs_2017)} 2014={len(recs_2014)} total={len(meta)}")

    label_map = {label: i for i, label in enumerate(sorted({r["type"] for r in recs_2017}))}
    (OUT_DIR / "label_mapping.json").write_text(
        json.dumps({str(v): k for k, v in label_map.items()}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    train, val, test = grouped_split(recs_2017, args.seed)
    print(f"2017 grouped split: train={len(train)} val={len(val)} test={len(test)}")
    split_data = {}
    event_stats: dict[str, dict] = {}
    manifest: dict = {
        "dataset": "plaid_2017_grouped",
        "window": args.window,
        "event_centred": True,
        "seed": args.seed,
        "normalisation": "per-record per-channel z-score",
        "split_protocol": "group holdout by (type, brand, model_number)",
        "label_mapping": {k: v for k, v in label_map.items()},
        "counts": {"train": len(train), "val": len(val), "test": len(test)},
        "descriptions": {"all": describe(recs_2017)},
    }
    for split, recs in (("train", train), ("val", val), ("test", test)):
        x, y, g, i, stats = build(recs, args.window, label_map)
        split_data[split] = (x, y, g, i)
        event_stats[split] = stats
        manifest["descriptions"][split] = {
            "records": len(recs),
            "types": dict(Counter(r["type"] for r in recs).most_common()),
            "groups": len(set(g)),
        }
        print(f"  {split}: X={x.shape} classes={len(set(y))} groups={len(set(g))}")

    train_groups = set(split_data["train"][2])
    test_groups = set(split_data["test"][2])
    manifest["leakage_check"] = {
        "train_test_group_overlap": len(train_groups & test_groups),
        "train_val_group_overlap": len(train_groups & set(split_data["val"][2])),
        "val_test_group_overlap": len(set(split_data["val"][2]) & test_groups),
    }
    inverse = {v: k for k, v in label_map.items()}
    y_test = split_data["test"][1]
    manifest["evaluable_classes"] = sorted({inverse[int(v)] for v in y_test})
    manifest["evaluable_class_count"] = len(manifest["evaluable_classes"])
    manifest["event_statistics"] = event_stats
    save_split(OUT_DIR / "plaid_2017_grouped.npz", split_data)
    print(f"wrote {OUT_DIR / 'plaid_2017_grouped.npz'}")

    if args.include_2014 and recs_2014:
        label_map_14 = {label: i for i, label in enumerate(sorted({r["type"] for r in recs_2014}))}
        tr, va, te = random_split(recs_2014, args.seed)
        data14 = {}
        event14: dict[str, dict] = {}
        for split, recs in (("train", tr), ("val", va), ("test", te)):
            # 2014 records live in the same 2017/2017 folder in this release.
            x, y, g, i, stats = build(recs, args.window, label_map_14)
            data14[split] = (x, y, g, i)
            event14[split] = stats
        save_split(OUT_DIR / "plaid_2014_random.npz", data14)
        manifest["plaid_2014_random"] = {
            "dataset": "plaid_2014_random",
            "records": len(recs_2014),
            "split_protocol": "record-level stratified random (no model ids; leakage caveat)",
            "counts": {k: int(v[0].shape[0]) for k, v in data14.items()},
            "label_mapping": {k: v for k, v in label_map_14.items()},
            "event_statistics": event14,
        }
        print(f"wrote {OUT_DIR / 'plaid_2014_random.npz'}")

    (OUT_DIR / "manifest_plaid.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"wrote {OUT_DIR / 'manifest_plaid.json'}")
    print(json.dumps({k: manifest[k] for k in ("counts", "leakage_check")}, indent=2))


if __name__ == "__main__":
    main()
