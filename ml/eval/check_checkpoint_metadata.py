"""Audit the ``metrics`` block stored next to each servable ONNX model.

Every ``ml/checkpoints/<appliance>_<model>.json`` carries a ``metrics`` block
that the backend exposes as the per-appliance ``confidence`` and that the
reports quote. That block is only trustworthy if it can be reproduced from the
ONNX file it ships with, on a named split, at the threshold stored beside it.

This audit recomputes MAE / State F1 / Event F1 from the ONNX model on **val**
and **test** at the checkpoint's own ``on_threshold``, then says, per field,
which split (if any) the stored number corresponds to.

A model whose stored MAE comes from one split while its F1 comes from another
(or from a different run) is reported as ``Inconsistent`` and the exit code is
1, so the check can gate a release.

Usage::

    cd ml
    .venv\\Scripts\\python.exe -m eval.check_checkpoint_metadata
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from eval.postprocess_report import CKPT_DIR, load_split, predict, sha256_file
from inference.engine import InferenceEngine
from preprocess.config import ROOT
from train.metrics import evaluate_all

FIELD_MAP = {"mae": "mae", "state_f1": "state_f1", "event_f1": "event_f1"}
ABLATION_PATH = CKPT_DIR / "ablation_metrics.json"


def _close(a: float, b: float, tolerance: float) -> bool:
    return abs(float(a) - float(b)) <= tolerance


def _ablated_runs(appliance: str, metrics: dict, tolerance: float) -> list[str]:
    """Ablation rows whose test metrics match the recomputed ones exactly."""
    if not ABLATION_PATH.exists():
        return []
    rows = json.loads(ABLATION_PATH.read_text(encoding="utf-8"))
    hits = []
    for row in rows:
        if row.get("appliance") != appliance:
            continue
        if all(_close(row.get(k, -1e9), metrics.get(k, 1e9), tolerance) for k in FIELD_MAP.values()):
            hits.append(row.get("run", ""))
    return hits


def audit(appliance: str, engine: InferenceEngine, tolerance: float, event_tol: int) -> dict:
    meta = engine.meta[appliance]
    stored = meta.get("metrics", {})
    threshold = float(meta["on_threshold"])
    stats = meta["stats"]

    computed = {}
    for split in ("val", "test"):
        y_true, x = load_split(appliance, split, stats)
        y_pred = predict(engine, appliance, x)
        computed[split] = evaluate_all(y_true, y_pred, threshold, event_tol=event_tol)

    verdicts = {}
    for field, metric_key in FIELD_MAP.items():
        if field not in stored:
            verdicts[field] = "missing"
            continue
        matches = [
            split
            for split in ("val", "test")
            if _close(stored[field], computed[split][metric_key], tolerance)
        ]
        verdicts[field] = "|".join(matches) if matches else "unmatched"

    sources = {v for v in verdicts.values() if v in ("val", "test")}
    status = "consistent" if len(sources) == 1 and "unmatched" not in verdicts.values() else "inconsistent"

    return {
        "appliance": appliance,
        "onnx": meta.get("onnx"),
        "onnx_sha256": sha256_file(CKPT_DIR / (meta.get("onnx") or f"{appliance}_attention.onnx")),
        "on_threshold": threshold,
        "stored": {f: stored.get(f) for f in FIELD_MAP},
        "computed": {split: {f: round(float(computed[split][k]), 4) for f, k in FIELD_MAP.items()} for split in computed},
        "verdict_per_field": verdicts,
        "status": status,
        "ablation_matches_test": _ablated_runs(appliance, computed["test"], tolerance),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--appliances", nargs="+", default=None)
    parser.add_argument("--event-tol", type=int, default=10)
    parser.add_argument("--tolerance", type=float, default=5e-3)
    parser.add_argument("--json", default=None, help="write the full audit to this path")
    args = parser.parse_args()

    engine = InferenceEngine(CKPT_DIR)
    appliances = args.appliances or engine.appliances
    results = [audit(app, engine, args.tolerance, args.event_tol) for app in appliances]

    print(f"{'appliance':16}{'field':10}{'stored':>9}{'val':>9}{'test':>9}  verdict")
    for result in results:
        for field in FIELD_MAP:
            stored = result["stored"][field]
            print(
                f"{result['appliance']:16}{field:10}"
                f"{stored if stored is None else round(float(stored), 4):>9}"
                f"{result['computed']['val'][field]:>9}{result['computed']['test'][field]:>9}"
                f"  {result['verdict_per_field'][field]}"
            )
        if result["ablation_matches_test"]:
            print(f"{'':16}test metrics reproduce ablation run(s): {result['ablation_matches_test']}")
        print()

    inconsistent = [r["appliance"] for r in results if r["status"] != "consistent"]
    if args.json:
        path = Path(args.json)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "tolerance": args.tolerance,
                    "event_tol_samples": args.event_tol,
                    "models": results,
                    "inconsistent": inconsistent,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"wrote {path}")

    if inconsistent:
        print(
            f"INCONSISTENT: {inconsistent}\n"
            "The stored metrics block cannot be reproduced from the shipped ONNX model "
            "on a single split; do not quote it as a measure of the served model."
        )
        return 1
    print(f"all {len(results)} checkpoint metadata blocks are reproducible")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
