"""Frozen midterm evidence must stay byte-identical (C4).

`scripts/manage_frozen.py --write` records the SHA-256 of every JSON file the
midterm report quotes; this test fails if one of them is overwritten (a re-run
must write `*_retrained_<date>.json` instead).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "ml" / "checkpoints" / "frozen_manifest.json"


def _normalize(data: bytes) -> bytes:
    """Normalize line endings so hashes are identical on Windows and Linux."""
    return data.replace(b"\\r\\n", b"\\n")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(_normalize(chunk))
    return digest.hexdigest()


def test_manifest_exists_and_lists_core_evidence():
    assert MANIFEST.exists(), "run scripts/manage_frozen.py --write"
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    files = payload["files"]
    for required in (
        "ml/checkpoints/ablation_metrics.json",
        "ml/checkpoints/cross_house_house2.json",
        "ml/checkpoints/whited_metrics.json",
        "data/processed/dataset_manifest.json",
    ):
        assert required in files, f"{required} missing from the frozen manifest"
    assert payload["frozen_from_commit"] == "b75abb4"


@pytest.mark.parametrize("relative", list(json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]) if MANIFEST.exists() else [])
def test_frozen_file_is_unchanged(relative: str):
    payload = json.loads(MANIFEST.read_text(encoding="utf-8"))
    expected = payload["files"][relative]["sha256"]
    path = ROOT / relative
    if not path.exists():
        pytest.skip(f"{relative} is not present on this machine")
    assert sha256(path) == expected, (
        f"{relative} changed; frozen evidence must never be overwritten — "
        f"write a *_retrained_<date>.json copy instead"
    )
