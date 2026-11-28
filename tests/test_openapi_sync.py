"""Keep ``openapi/NILM.json`` in sync with the running FastAPI application.

The published contract file is what the web/mobile clients and the reviewer read,
so a route change that forgets to regenerate it is a real defect (the handoff
checklist calls this out explicitly: "openapi/NILM.json is regenerated if
routes changed").
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

SPEC_PATH = Path(__file__).resolve().parents[1] / "openapi" / "NILM.json"
HTTP_METHODS = ("get", "post", "put", "patch", "delete", "options", "head")


@pytest.fixture(scope="module")
def documented() -> dict:
    assert SPEC_PATH.exists(), f"missing contract file: {SPEC_PATH}"
    return json.loads(SPEC_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def live() -> dict:
    from app.main import app

    return app.openapi()


def test_contract_file_covers_exactly_the_live_paths(documented, live):
    missing = sorted(set(live["paths"]) - set(documented["paths"]))
    stale = sorted(set(documented["paths"]) - set(live["paths"]))
    assert not missing, (
        f"{len(missing)} live path(s) missing from openapi/NILM.json: {missing}. "
        "Run: python scripts/export_openapi.py"
    )
    assert not stale, f"{len(stale)} documented path(s) no longer exist: {stale}"


def test_every_documented_path_exposes_the_same_methods(documented, live):
    problems = []
    for path, item in documented["paths"].items():
        live_item = live["paths"].get(path)
        if live_item is None:
            continue
        documented_methods = {m for m in HTTP_METHODS if m in item}
        live_methods = {m for m in HTTP_METHODS if m in live_item}
        if documented_methods != live_methods:
            problems.append(
                f"{path}: documented={sorted(documented_methods)} live={sorted(live_methods)}"
            )
    assert not problems, "\n".join(problems)


def test_contract_metadata_matches_the_app(documented, live):
    assert documented["info"]["title"] == live["info"]["title"]
    assert documented["info"]["version"] == live["info"]["version"]
