"""Record the exact environment of the current machine to JSON.

Run this on every machine that produces evidence (5070, 3070) and commit the
result. `requirements.lock.txt` pins the packages; this JSON pins the runtime
(python, platform, CUDA, GPU).

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe ..\\scripts\\record_env.py --label 5070
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "evidence"

PACKAGES = [
    "torch",
    "numpy",
    "pandas",
    "h5py",
    "hdf5plugin",
    "onnx",
    "onnxruntime",
    "scikit-learn",
    "matplotlib",
    "pydantic",
    "fastapi",
    "uvicorn",
    "sqlalchemy",
]


def package_versions() -> dict[str, str]:
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = "not-installed"
    return versions


def gpu_info() -> dict:
    try:
        import torch

        if torch.cuda.is_available():
            return {
                "cuda": torch.version.cuda,
                "device": torch.cuda.get_device_name(0),
                "capability": ".".join(str(v) for v in torch.cuda.get_device_capability(0)),
            }
    except Exception:  # noqa: BLE001 - environment recording must never fail the build
        pass
    return {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", default="unknown", help="machine label, e.g. 5070 or 3070")
    args = parser.parse_args()

    payload = {
        "label": args.label,
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "packages": package_versions(),
        "gpu": gpu_info(),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"environment_{args.label}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {path}")
    for key, value in payload.items():
        if key not in ("packages", "gpu"):
            print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
