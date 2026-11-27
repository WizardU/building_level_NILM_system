"""Train and evaluate the PLAID 2017 group-holdout classifier (P2-5).

Data: ``data/processed/plaid/plaid_2017_grouped.npz`` — 719 records, 11 classes,
splits 487/96/136 by (type, brand, model) group with zero leakage.

Model: Random Forest on compact, physically meaningful features rather than the
raw 2x8192 window (487 training records cannot support 16k features):

* the V-I window block-averaged to 256 points per channel;
* per-channel summary statistics (mean, std, min, max);
* electrical magnitudes of the current channel (peak, RMS, crest factor,
  active power from the i·v product, form factor, THD-free spectral spread).

Reported: top-1, top-3 and macro-F1 on val and test, plus per-class F1.

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe -m train.train_plaid
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, top_k_accuracy_score
from sklearn.preprocessing import StandardScaler

from preprocess.config import ROOT

NPZ = ROOT / "data" / "processed" / "plaid" / "plaid_2017_grouped.npz"
LABELS = ROOT / "data" / "processed" / "plaid" / "label_mapping.json"
MANIFEST = ROOT / "data" / "processed" / "plaid" / "manifest_plaid.json"
OUT = ROOT / "ml" / "checkpoints" / "plaid_metrics.json"
MODEL_OUT = ROOT / "ml" / "checkpoints" / "plaid_rf.joblib"

DOWNSAMPLE = 256


def features(x: np.ndarray) -> np.ndarray:
    """(N, 2, L) normalised V/I windows -> (N, F) compact features."""
    n, channels, length = x.shape
    block = max(length // DOWNSAMPLE, 1)
    trimmed = x[:, :, : block * DOWNSAMPLE]
    down = trimmed.reshape(n, channels, DOWNSAMPLE, block).mean(axis=3)  # (N,2,256)

    current = x[:, 0, :]
    voltage = x[:, 1, :]
    i_peak = np.abs(current).max(axis=1)
    i_rms = np.sqrt(np.mean(current**2, axis=1))
    crest = i_peak / (i_rms + 1e-8)
    form = i_rms / (np.abs(current).mean(axis=1) + 1e-8)
    active = np.mean(current * voltage, axis=1)
    # spectral spread of the current channel (cheap proxy for harmonics)
    spectrum = np.abs(np.fft.rfft(current, axis=1))
    spectrum = spectrum / (spectrum.sum(axis=1, keepdims=True) + 1e-8)
    freqs = np.arange(spectrum.shape[1])
    centroid = (spectrum * freqs).sum(axis=1)
    bandwidth = np.sqrt((spectrum * (freqs - centroid[:, None]) ** 2).sum(axis=1))

    stats = np.concatenate(
        [
            x.mean(axis=2),
            x.std(axis=2),
            x.min(axis=2),
            x.max(axis=2),
        ],
        axis=1,
    )
    physics = np.stack([i_peak, i_rms, crest, form, active, centroid, bandwidth], axis=1)
    return np.concatenate([down.reshape(n, -1), stats, physics], axis=1).astype(np.float32)


def evaluate(model, scaler, x, y, name: str) -> dict:
    proba = model.predict_proba(scaler.transform(x))
    proba = np.nan_to_num(proba, nan=0.0)
    top1 = accuracy_score(y, proba.argmax(axis=1))
    top3 = (
        top_k_accuracy_score(y, proba, k=3, labels=np.arange(proba.shape[1]))
        if proba.shape[1] >= 3
        else float("nan")
    )
    macro = f1_score(y, proba.argmax(axis=1), average="macro", zero_division=0)
    per_class = f1_score(y, proba.argmax(axis=1), average=None, zero_division=0)
    print(f"{name:6} n={len(y):4d}  top-1 {top1*100:5.1f}%  top-3 {top3*100:5.1f}%  macro-F1 {macro:.3f}")
    return {
        "n": int(len(y)),
        "top1": round(float(top1), 4),
        "top3": round(float(top3), 4),
        "macro_f1": round(float(macro), 4),
        "per_class_f1": [round(float(v), 4) for v in per_class],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trees", type=int, default=400)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="sklearn workers; keep 1 where process pools are sandboxed (-1 for all cores)",
    )
    args = parser.parse_args()

    data = np.load(NPZ)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    labels = json.loads(LABELS.read_text(encoding="utf-8"))
    classes = [labels[str(i)] for i in range(len(labels))]

    x_train, y_train = data["X_train"], data["y_train"]
    x_val, y_val = data["X_val"], data["y_val"]
    x_test, y_test = data["X_test"], data["y_test"]
    print(f"train {x_train.shape} val {x_val.shape} test {x_test.shape} | classes {len(classes)}")
    print(f"group leakage check: {manifest['leakage_check']}")

    f_train, f_val, f_test = features(x_train), features(x_val), features(x_test)
    print(f"features per record: {f_train.shape[1]}")

    scaler = StandardScaler().fit(f_train)
    model = RandomForestClassifier(
        n_estimators=args.trees, n_jobs=args.jobs, random_state=args.seed, class_weight="balanced_subsample"
    )
    model.fit(scaler.transform(f_train), y_train)

    val_metrics = evaluate(model, scaler, f_val, y_val, "val")
    test_metrics = evaluate(model, scaler, f_test, y_test, "test")

    val_metrics["per_class_f1"] = {
        classes[i]: v for i, v in enumerate(val_metrics["per_class_f1"])
    }
    test_metrics["per_class_f1"] = {
        classes[i]: v for i, v in enumerate(test_metrics["per_class_f1"])
    }

    record = {
        "dataset": "PLAID 2017 (grouped holdout)",
        "model": f"RandomForest({args.trees}, class_weight=balanced_subsample)",
        "features": {
            "downsample_points": DOWNSAMPLE,
            "n_features": int(f_train.shape[1]),
            "groups": ["V-I block means (2x256)", "per-channel mean/std/min/max", "i_peak/i_rms/crest/form/active/spectral centroid/bandwidth"],
        },
        "split": {"train": int(len(y_train)), "val": int(len(y_val)), "test": int(len(y_test))},
        "group_leakage_check": manifest["leakage_check"],
        "classes": classes,
        "evaluable_class_count": manifest.get("evaluable_class_count"),
        "val": val_metrics,
        "test": test_metrics,
        "seed": args.seed,
        "note": "Same protocol as the WHITED baseline (group holdout); not comparable to a raw-waveform CNN.",
    }
    OUT.write_text(json.dumps(record, indent=2), encoding="utf-8")
    joblib.dump({"scaler": scaler, "model": model, "classes": classes}, MODEL_OUT)
    print(f"\nwrote {OUT} and {MODEL_OUT}")


if __name__ == "__main__":
    main()
