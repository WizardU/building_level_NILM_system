"""Check whether the exported ONNX models reproduce ablation_metrics.json.

Run this on the machine that holds the frozen artifacts (the 3070). It evaluates
every `{appliance}_{model}.onnx` on the packaged test split and prints the
difference against the corresponding row in `ablation_metrics.json`, which is the
file the midterm report's numbers come from.

On the verification machine the five shipped attention ONNX scored 11.52 W macro
against 10.45 W in ablation_metrics.json — i.e. the exported weights were a
different training draw. A difference below ~0.2 W per appliance means the export
is the evaluated model.

Usage (from NILM/ml):

    .venv\\Scripts\\python.exe ..\\scripts\\check_onnx_vs_ablation.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import h5py
import numpy as np
import onnxruntime as ort

ROOT = Path(__file__).resolve().parents[1]
CKPT = ROOT / "ml" / "checkpoints"
MANIFEST = ROOT / "data" / "processed" / "dataset_manifest.json"
ABLATION = CKPT / "ablation_metrics.json"
BATCH = 512


def predict(onnx_path: Path, x: np.ndarray) -> np.ndarray:
    session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    chunks = [
        session.run(None, {"aggregate": x[i : i + BATCH]})[0].reshape(-1)
        for i in range(0, len(x), BATCH)
    ]
    return np.concatenate(chunks)


def main() -> int:
    if not MANIFEST.exists() or not ABLATION.exists():
        print(f"missing {MANIFEST} or {ABLATION}")
        return 2
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows = {
        (r["appliance"], r["model"], r["loss"]): r
        for r in json.loads(ABLATION.read_text(encoding="utf-8"))
    }

    results: dict[str, dict] = {}
    mismatches = 0
    print(f"{'appliance':16}{'model':10}{'onnx MAE':>10}{'ablation':>10}{'diff':>8}")
    for appliance in manifest["appliances"]:
        stats = manifest["stats"][appliance]
        with h5py.File(ROOT / manifest["files"][appliance]["test"], "r") as handle:
            x = handle["x"][:].astype(np.float32)
            y = handle["y"][:].astype(np.float32)
        y_true = y * stats["y_std"] + stats["y_mean"]
        for model in ("attention", "baseline", "dilated"):
            onnx_path = CKPT / f"{appliance}_{model}.onnx"
            if not onnx_path.exists():
                continue
            y_pred = predict(onnx_path, x) * stats["y_std"] + stats["y_mean"]
            mae = float(np.mean(np.abs(y_true - y_pred)))
            reference = rows.get((appliance, model, "mse"), {}).get("mae")
            diff = None if reference is None else mae - reference
            if diff is not None and abs(diff) > 0.2:
                mismatches += 1
            results.setdefault(appliance, {})[model] = {
                "onnx_mae": round(mae, 3),
                "ablation_mae": reference,
                "diff": None if diff is None else round(diff, 3),
            }
            print(
                f"{appliance:16}{model:10}{mae:>10.2f}"
                f"{(reference if reference is not None else float('nan')):>10.2f}"
                f"{(diff if diff is not None else float('nan')):>+8.2f}"
            )

    out = CKPT / "onnx_vs_ablation.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nwrote {out}")
    print(f"{mismatches} appliance/model pair(s) differ by more than 0.2 W")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
