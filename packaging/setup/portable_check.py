#!/usr/bin/env python
"""Portable-package self check: structure, artifacts, manifests and key metrics.

Run from the package root:  python setup\\portable_check.py
Exit code 0 = all checks passed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPLIANCES = ["fridge", "kettle", "microwave", "dishwasher", "washing_machine"]

results: list[tuple[bool, str, str]] = []


def check(label: str, rel: str, min_bytes: int = 1, kind: str = "file") -> Path | None:
    path = ROOT / rel
    if kind == "dir":
        ok = path.is_dir()
        detail = "dir" if ok else "missing"
    else:
        ok = path.is_file() and path.stat().st_size >= min_bytes
        detail = f"{path.stat().st_size / 1e6:.1f} MB" if path.is_file() else "missing"
    results.append((ok, label, f"{rel} ({detail})"))
    return path if ok else None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--hash", action="store_true", help="Also print SHA-256 of the ONNX models")
    args = parser.parse_args()

    check("package README", "README_PORTABLE.md")
    check("version", "VERSION.txt")
    check("manifest", "MANIFEST.sha256")

    check("backend app", "NILM/backend/app/main.py")
    check("backend requirements", "NILM/backend/requirements.txt")
    check("backend database", "NILM/backend/nilm.db", 100_000)
    check("ml model code", "NILM/ml/models/seq2point.py")
    check("ml training code", "NILM/ml/train/train_one.py")
    check("plaid loader", "NILM/ml/preprocess/plaid.py")
    check("redd loader", "NILM/ml/preprocess/redd.py")
    check("web package", "NILM/web/package.json")
    check("mobile package", "NILM/mobile/package.json")
    check("openapi contract", "NILM/openapi/NILM.json")
    check("model evidence", "NILM/MODEL_EVIDENCE.md")
    check("next-steps plan", "NILM/NEXT_STEPS_PLAN.md")

    onnx_paths = []
    for app in APPLIANCES:
        p = check(f"{app} attention ONNX", f"NILM/ml/checkpoints/{app}_attention.onnx", 20_000_000)
        if p:
            onnx_paths.append(p)

    for app in APPLIANCES:
        for split in ("train", "val", "test"):
            check(
                f"{app} {split} windows",
                f"NILM/data/processed/ukdale_house1_{app}_{split}.h5",
                1_000_000,
            )

    manifest_path = check("UK-DALE manifest", "NILM/data/processed/dataset_manifest.json")
    if manifest_path:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            apps = sorted(manifest.get("files", {}))
            print(f"  UK-DALE manifest appliances: {apps}")
        except Exception as exc:  # noqa: BLE001
            results.append((False, "UK-DALE manifest parse", str(exc)))

    plaid_npz = check("PLAID grouped dataset", "NILM/data/processed/plaid/plaid_2017_grouped.npz", 10_000_000)
    plaid_manifest = check("PLAID manifest", "NILM/data/processed/plaid/manifest_plaid.json")
    if plaid_manifest:
        try:
            pm = json.loads(plaid_manifest.read_text(encoding="utf-8"))
            print(f"  PLAID counts: {pm.get('counts')}")
            print(f"  PLAID leakage: {pm.get('leakage_check')}")
            leak = pm.get("leakage_check", {})
            if any(int(v) != 0 for v in leak.values()):
                results.append((False, "PLAID group leakage", str(leak)))
        except Exception as exc:  # noqa: BLE001
            results.append((False, "PLAID manifest parse", str(exc)))

    check("WHITED classifier", "NILM/ml/checkpoints/whited_classifier.joblib", 1_000_000)

    redd_manifest = check("REDD manifest", "NILM/data/processed/redd_dataset_manifest.json")
    if redd_manifest:
        try:
            rm = json.loads(redd_manifest.read_text(encoding="utf-8"))
            print(f"  REDD counts: {rm.get('window_counts')}")
            print(f"  REDD evaluable: {rm.get('evaluable_appliances')}")
            check("REDD fridge test", "NILM/data/processed/redd_cross_building_fridge_test.h5", 1_000_000)
        except Exception as exc:  # noqa: BLE001
            results.append((False, "REDD manifest parse", str(exc)))

    check("course repo", "NILM_course/.git", kind="dir")
    check("course bundle", "NILM_course_integration_2026-11-25.bundle", 100_000)

    check("proposal docx", "docs/FYP042Proposal.docx", 500_000)
    check("progress report docx", "docs/FYP-042Progress Report (USP-8epoch).docx", 200_000)
    check("progress report pdf", "docs/FYP-042Progress Report (USP-8epoch).pdf", 200_000)
    check("review response pptx", "docs/NILM_Review_Response_11.25_v7_final.pptx", 1_000_000)
    check("plan docx", "docs/NEXT_STEPS_PLAN.docx", 10_000)

    for ok, label, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {label}: {detail}")

    failures = [r for r in results if not r[0]]
    print()
    if args.hash and onnx_paths:
        for p in onnx_paths:
            print(f"SHA256 {p.name}: {sha256(p)}")

    total = sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file())
    print(f"package files: {sum(1 for p in ROOT.rglob('*') if p.is_file())}, total: {total / 1e9:.2f} GB")
    print(f"checks: {len(results) - len(failures)} passed, {len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
