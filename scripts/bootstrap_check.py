"""Bootstrap check for a teammate machine.

Verifies that this machine can run the improvement tasks: Python version, core
packages, the four datasets (raw and processed), the repository state, and the
GPU. Exits non-zero when something required is missing and prints the exact
command to fix it.

Usage (from the repository root):
    ml\\.venv\\Scripts\\python.exe scripts/bootstrap_check.py
    ml\\.venv\\Scripts\\python.exe scripts/bootstrap_check.py --record-env --label yang-pc
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIN_PYTHON = (3, 11)

REQUIRED_PACKAGES = [
    "numpy",
    "pandas",
    "h5py",
    "hdf5plugin",
    "onnx",
    "onnxruntime",
    "scikit-learn",
    "matplotlib",
    "torch",
]

# path -> (description, required_for)
DATA = {
    "data/raw/ukdale.h5": ("UK-DALE 5.9 GB NILMTK HDF5", "UK-DALE 训练/重跑"),
    "data/raw/redd.h5": ("REDD 0.4 GB HDF5", "跨建筑训练"),
    "data/processed/dataset_manifest.json": ("UK-DALE 窗口清单", "UK-DALE 训练"),
    "data/processed/ukdale_house1_fridge_train.h5": ("UK-DALE 窗口（示意，各电器同目录）", "UK-DALE 训练"),
    "data/processed/redd_dataset_manifest.json": ("REDD 窗口清单", "跨建筑训练"),
    "data/processed/plaid/plaid_2017_grouped.npz": ("PLAID 分组数据（含 8192 点波形）", "PLAID CNN"),
    "preprocessing/WHITED/DATEN": ("WHITED 原始 FLAC（1339 个）", "WHITED 40 类 CNN"),
    "preprocessing/WHITED/whited_processed_data/whited_dataset_v2.npz": ("WHITED v2 波形窗口", "WHITED CNN"),
}


def check_python() -> list[str]:
    problems = []
    if sys.version_info[:2] < MIN_PYTHON:
        problems.append(
            f"python {sys.version.split()[0]} < {MIN_PYTHON[0]}.{MIN_PYTHON[1]}; "
            "use the bundled Python 3.12 runtime"
        )
    else:
        print(f"  ok   python {sys.version.split()[0]}")
    return problems


def check_packages() -> list[str]:
    from importlib import metadata

    problems = []
    for name in REQUIRED_PACKAGES:
        try:
            version = metadata.version(name)
            print(f"  ok   {name} {version}")
        except metadata.PackageNotFoundError:
            problems.append(f"missing package {name}: pip install -r ml/requirements.lock.txt")
    return problems


def check_torch() -> list[str]:
    problems = []
    try:
        import torch
    except ImportError:
        problems.append("torch not importable: pip install -r ml/requirements.lock.txt")
        return problems
    print(f"  ok   torch {torch.__version__} cuda={torch.version.cuda}")
    if torch.cuda.is_available():
        name = torch.cuda.get_device_name(0)
        memory_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
        print(f"  ok   GPU {name} ({memory_gb:.1f} GB)")
        if memory_gb < 6:
            problems.append("GPU has < 6 GB VRAM; training 599-sample windows may OOM at batch 128")
    else:
        problems.append("CUDA is not available; training works on CPU but is very slow")
    return problems


def check_data() -> list[str]:
    problems = []
    # The repository root contains preprocessing/; the portable package keeps it
    # one level above NILM/, so accept both layouts.
    roots = [ROOT, ROOT.parent]
    for relative, (description, purpose) in DATA.items():
        path = next((candidate / relative for candidate in roots if (candidate / relative).exists()), None)
        if path is not None:
            if path.is_dir():
                count = sum(1 for _ in path.rglob("*"))
                print(f"  ok   {relative} ({count} files) — {purpose}")
            else:
                print(f"  ok   {relative} ({path.stat().st_size / 1e6:.1f} MB) — {purpose}")
        else:
            problems.append(f"missing {relative} ({description}) — needed for {purpose}; see docs/TEAM_ONBOARDING.md §3")
    return problems


def check_git() -> list[str]:
    problems = []
    try:
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
        print(f"  ok   git branch={branch} commit={commit}")
        if branch in ("main", "master"):
            problems.append("on main: create your own branch (feat/<name>-<topic>) before working")
    except (subprocess.CalledProcessError, FileNotFoundError):
        problems.append("not a git checkout: clone the repository first (docs/TEAM_ONBOARDING.md §1)")
    return problems


def write_env_record(label: str) -> None:
    script = ROOT / "scripts" / "record_env.py"
    subprocess.run([sys.executable, str(script), "--label", label], cwd=ROOT / "ml", check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--record-env", action="store_true", help="also write docs/evidence/environment_<label>.json")
    parser.add_argument("--label", default="teammate", help="machine label for the environment record")
    args = parser.parse_args()

    print(f"Bootstrap check on {platform.node()} ({platform.platform()})")
    problems: list[str] = []
    for section, fn in (
        ("Python", check_python),
        ("Packages", check_packages),
        ("GPU", check_torch),
        ("Data", check_data),
        ("Git", check_git),
    ):
        print(f"\n[{section}]")
        problems.extend(fn())

    if args.record_env:
        print("\n[Recording environment]")
        write_env_record(args.label)

    print()
    if problems:
        print(f"{len(problems)} problem(s) found:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("All checks passed: this machine can run the improvement tasks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
