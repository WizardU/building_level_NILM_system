"""Record and verify checksums of the frozen midterm evidence files.

The midterm report quotes numbers that come from a specific set of JSON files
(commit b75abb4 on the 3070). Those files are frozen: they must never be
overwritten by a re-run. Re-trained outputs get a `_retrained_<date>` suffix
instead, and binary artifacts (ONNX, .pt) stay out of git but follow the same
"never overwrite" rule.

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe ..\\scripts\\manage_frozen.py --write
    .venv\\Scripts\\python.exe ..\\scripts\\manage_frozen.py --verify
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "ml" / "checkpoints" / "frozen_manifest.json"

# Paths are relative to NILM/. Only text evidence is listed: it must be
# byte-identical on every machine, so verification is meaningful there.
FROZEN = {
    "ml/checkpoints/ablation_metrics.json": "report Tables 5.1/5.3 (3 models x 2 losses x 5 appliances)",
    "ml/checkpoints/loss_ablation.json": "report Table 5.3 weighted-Huber rows",
    "ml/checkpoints/cross_house_house2.json": "report Table 5.3 House 2 cross-house columns",
    "ml/checkpoints/whited_metrics.json": "report WHITED 44.1 % top-1 / 71.8 % top-3",
    "ml/checkpoints/plaid_metrics.json": "report PLAID 61.0 % top-1 / 85.3 % top-3",
    "ml/checkpoints/model_manifest.json": "serving manifest referenced by /readyz",
    "data/processed/dataset_manifest.json": "UK-DALE split, stats and window counts",
    "data/processed/redd_dataset_manifest.json": "REDD cross-building split",
}


def _normalize(data: bytes) -> bytes:
    """Normalize line endings so hashes are identical on Windows and Linux."""
    return data.replace(b"\\r\\n", b"\\n")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(_normalize(chunk))
    return digest.hexdigest()


def write_manifest() -> int:
    entries = {}
    for relative, role in FROZEN.items():
        path = ROOT / relative
        if not path.exists():
            print(f"MISSING {relative}")
            continue
        entries[relative] = {
            "sha256": sha256(path),
            "size": path.stat().st_size,
            "role": role,
        }
    payload = {
        "frozen_from_commit": "b75abb4",
        "policy": (
            "Frozen: never overwrite. A re-run writes <name>_retrained_<date>.json; "
            "binary artifacts (ONNX/.pt) are never overwritten either and are "
            "re-exported into serving/ with an updated manifest."
        ),
        "files": entries,
    }
    MANIFEST.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {MANIFEST} ({len(entries)} files)")
    return 0


def verify_manifest() -> int:
    if not MANIFEST.exists():
        print(f"missing {MANIFEST}; run --write first")
        return 2
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    failures = 0
    for relative, entry in payload.get("files", {}).items():
        path = ROOT / relative
        if not path.exists():
            print(f"MISSING  {relative}")
            failures += 1
            continue
        actual = sha256(path)
        if actual != entry["sha256"]:
            print(f"CHANGED  {relative}\n         expected {entry['sha256']}\n         actual   {actual}")
            failures += 1
        else:
            print(f"ok       {relative}")
    if failures:
        print(f"\n{failures} frozen file(s) changed or missing — the midterm evidence is no longer intact")
        return 1
    print(f"\nall {len(payload.get('files', {}))} frozen files intact")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.write == args.verify:
        parser.error("choose exactly one of --write / --verify")
    return write_manifest() if args.write else verify_manifest()


if __name__ == "__main__":
    sys.exit(main())
