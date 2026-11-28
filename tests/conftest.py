"""Pytest configuration for the NILM workspace.

The backend reads its settings from the environment when ``app.config`` is
imported, so isolation has to happen before any ``app.*`` import:

* ``DATABASE_URL`` -> a throw-away SQLite file seeded with the demo data;
* ``MODEL_DIR``    -> an empty directory, so the API runs on its heuristic
  fallback and CI never needs the 195 MB of ONNX weights;
* ``SEED_DEMO``    -> true, so the demo building/meter/appliances exist.

Both source roots are put on ``sys.path`` so the ML packages (``eval``,
``inference``, ``preprocess``, ``train``) and the backend (``app``) import the
same way they do from their own working directories.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
ML_DIR = ROOT / "ml"

for path in (str(BACKEND_DIR), str(ML_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

# A plain directory under the workspace (not tempfile.mkdtemp, whose 0700 DACL
# breaks under the Windows sandbox). Children inherit normal permissions.
_TMP_DIR = ROOT / ".pytest-tmp" / uuid.uuid4().hex[:12]
(_TMP_DIR / "no-models").mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
os.environ["MODEL_DIR"] = str(_TMP_DIR / "no-models")
os.environ["SEED_DEMO"] = "true"
# The service fails closed without a model by default (C5: never fabricate
# appliance series). The tests explicitly opt into the heuristic so the API
# smoke tests can exercise the full stack without the 195 MB of ONNX weights.
os.environ["ALLOW_HEURISTIC"] = "true"

import pytest  # noqa: E402


@pytest.fixture
def work_dir() -> Path:
    """A fresh, writable directory under the workspace.

    ``pytest``'s ``tmp_path`` is not used on purpose: its base directory is
    created with a restrictive DACL, which the Windows sandbox cannot write
    into.
    """
    path = ROOT / ".pytest-tmp" / uuid.uuid4().hex[:12]
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture(scope="session")
def client():
    """TestClient with the app lifespan (schema + demo seed) executed once."""
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def token(client) -> str:
    response = client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]["access_token"]


@pytest.fixture(scope="session")
def auth(token) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def meter_id(client, auth) -> int:
    response = client.get("/api/v1/meters", headers=auth)
    assert response.status_code == 200, response.text
    payload = response.json()["data"]
    assert payload["total"] >= 1
    return int(payload["items"][0]["id"])
