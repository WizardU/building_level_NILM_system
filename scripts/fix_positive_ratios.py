"""Recompute the manifest's positive_ratios on raw watts.

The packaged `dataset_manifest.json` records ON ratios that are wrong for the
sparse appliances (kettle 0.991 vs a true 0.006, microwave 0.998 vs 0.004,
dishwasher 0.831 vs 0.023). The ratio must compare the *denormalised* target
against the appliance's ON threshold, which is what this script does.

Usage (from NILM/ml):

    .venv\\Scripts\\python.exe ..\\scripts\\fix_positive_ratios.py            # dry run
    .venv\\Scripts\\python.exe ..\\scripts\\fix_positive_ratios.py --write    # rewrite manifest
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "ml") not in sys.path:
    sys.path.insert(0, str(ROOT / "ml"))

try:
    from preprocess.config import ON_THRESHOLDS
except Exception:  # pragma: no cover - keep the script usable standalone
    ON_THRESHOLDS = {
        "fridge": 50.0,
        "kettle": 500.0,
        "microwave": 200.0,
        "dishwasher": 100.0,
        "washing_machine": 100.0,
    }

MANIFEST = ROOT / "data" / "processed" / "dataset_manifest.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="rewrite the manifest in place")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    changed = 0
    print(f"{'appliance':16}{'split':8}{'recorded':>10}{'true':>10}{'delta':>9}")
    for appliance in manifest["appliances"]:
        stats = manifest["stats"][appliance]
        threshold = float(ON_THRESHOLDS.get(appliance, 50.0))
        for split in manifest["files"][appliance]:
            with h5py.File(ROOT / manifest["files"][appliance][split], "r") as handle:
                y = handle["y"][:].astype(np.float64)
            watts = y * stats["y_std"] + stats["y_mean"]
            truth = float(np.mean(watts >= threshold))
            recorded = float(manifest["positive_ratios"][appliance][split])
            delta = truth - recorded
            if abs(delta) > 1e-4:
                changed += 1
            print(f"{appliance:16}{split:8}{recorded:>10.4f}{truth:>10.4f}{delta:>+9.4f}")
            if args.write:
                manifest["positive_ratios"][appliance][split] = truth

    if args.write:
        MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"\nrewrote {MANIFEST}")
    else:
        print(f"\n{changed} value(s) differ; rerun with --write to fix")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
