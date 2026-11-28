"""Retrain the WHITED classifier from the cached feature matrix.

The packaged project does not ship `data/raw/whited` (raw 44.1 kHz waveforms);
what it does ship is `ml/checkpoints/whited_features.npz` with the 19-dim
handcrafted features, labels, device groups and the fixed device-holdout split.
This script reproduces the RandomForest / LogisticRegression comparison and the
metrics schema of `ml/preprocess/whited.py` without touching the raw waveforms.

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe ..\\scripts\\train_whited_features.py
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
CKPT = ROOT / "ml" / "checkpoints"
FEATURES = CKPT / "whited_features.npz"
METRICS = CKPT / "whited_metrics.json"


def top_k_accuracy(probabilities: np.ndarray, y_true: np.ndarray, labels: np.ndarray, k: int = 3) -> float:
    top = labels[np.argsort(probabilities, axis=1)[:, -k:]]
    return float(np.mean([y_true[i] in top[i] for i in range(len(y_true))]))


def main() -> int:
    data = np.load(FEATURES, allow_pickle=True)
    x, y = data["x"], data["y"]
    train_idx, test_idx = data["train_idx"], data["test_idx"]
    x_train, x_test = x[train_idx], x[test_idx]
    y_train, y_test = y[train_idx], y[test_idx]

    candidates = {
        "random_forest": RandomForestClassifier(
            n_estimators=400,
            min_samples_leaf=1,
            class_weight="balanced_subsample",
            n_jobs=1,
            random_state=42,
        ),
        "logistic_regression": make_pipeline(
            StandardScaler(),
            LogisticRegression(max_iter=3000, class_weight="balanced"),
        ),
    }

    results: dict[str, dict] = {}
    best_name, best_model, best_f1 = None, None, -1.0
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        predictions = model.predict(x_test)
        probabilities = model.predict_proba(x_test)
        classes = np.asarray(model.classes_)
        accuracy = float(accuracy_score(y_test, predictions))
        macro_f1 = float(f1_score(y_test, predictions, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(y_test, predictions, average="weighted", zero_division=0))
        top3 = top_k_accuracy(probabilities, y_test, classes, k=3)
        results[name] = {
            "accuracy": round(accuracy, 4),
            "macro_f1": round(macro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "top3_accuracy": round(top3, 4),
        }
        print(f"  {name}: top1={accuracy:.3f} macroF1={macro_f1:.3f} top3={top3:.3f}")
        if macro_f1 > best_f1:
            best_name, best_model, best_f1 = name, model, macro_f1

    report = classification_report(
        y_test,
        best_model.predict(x_test),
        labels=sorted(set(y_test)),
        output_dict=True,
        zero_division=0,
    )
    per_class = [
        {
            "label": label,
            "support": int(report[label]["support"]),
            "precision": round(float(report[label]["precision"]), 4),
            "recall": round(float(report[label]["recall"]), 4),
            "f1": round(float(report[label]["f1-score"]), 4),
        }
        for label in sorted(set(y_test))
    ]

    previous = {}
    if METRICS.exists():
        try:
            previous = json.loads(METRICS.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            previous = {}

    metrics = {
        "dataset": previous.get("dataset", "WHITED v1.1"),
        "source": previous.get("source", "https://huggingface.co/datasets/maduschek/WHITED"),
        "license": previous.get("license", "CC BY 4.0"),
        "features": previous.get("features", []),
        "samples": int(len(y)),
        "classes": int(len(set(y))),
        "split": {
            "type": "device_holdout",
            "seed": 42,
            "train": int(len(train_idx)),
            "test": int(len(test_idx)),
            "train_devices": int(len(set(data["groups"][train_idx]))),
            "test_devices": int(len(set(data["groups"][test_idx]))),
        },
        "models": results,
        "best_model": best_name,
        "per_class": per_class,
        "retrained_from_cache": "ml/checkpoints/whited_features.npz",
    }
    METRICS.write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {METRICS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
