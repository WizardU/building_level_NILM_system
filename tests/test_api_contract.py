"""API contract tests against ``TestClient`` with the heuristic backend.

No ONNX weights are needed: ``conftest`` points ``MODEL_DIR`` at an empty
directory, so the app must stay honest and report ``backend=heuristic`` and
``status=degraded`` on ``/readyz``. These tests are the CI-safe replacement for
``scripts/smoke_api.py`` (which needs a live server and the real models).
"""

from __future__ import annotations

import urllib.parse
from datetime import datetime, timedelta, timezone

import pytest

EXPECTED_APPLIANCES = {"fridge", "kettle", "microwave", "dishwasher", "washing_machine"}


def _data(response):
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["code"] == 200
    assert "timestamp" in body
    return body["data"]


def _window(hours: int = 2) -> str:
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    start = now - timedelta(hours=hours)
    query = urllib.parse.urlencode(
        {
            "meter_id": 101,
            "start": start.isoformat().replace("+00:00", "Z"),
            "end": now.isoformat().replace("+00:00", "Z"),
        }
    )
    return query


# --------------------------------------------------------------------------- liveness


def test_health_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/healthz").json() == {"status": "ok"}


def test_readyz_is_honest_about_the_missing_models(client):
    response = client.get("/readyz")
    # no ONNX weights in CI -> degraded, not a fake "ok"
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"]["ok"] is True
    assert body["inference"]["backend"] == "heuristic"
    assert body["models_ready"] is False


# --------------------------------------------------------------------------- auth


def test_login_returns_a_token_and_the_user(client):
    data = _data(
        client.post("/api/v1/auth/login", json={"username": "admin", "password": "admin123"})
    )
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["expires_in"] > 0
    assert data["user"]["username"] == "admin"


def test_login_with_a_bad_password_is_401_with_the_error_envelope(client):
    response = client.post("/api/v1/auth/login", json={"username": "admin", "password": "nope"})
    assert response.status_code == 401
    body = response.json()
    assert body["code"] == 401
    assert body["data"] is None
    assert "invalid" in body["message"].lower()


def test_protected_routes_require_a_token(client):
    response = client.get("/api/v1/meters")
    assert response.status_code == 401


def test_me_matches_the_logged_in_user(client, auth):
    data = _data(client.get("/api/v1/auth/me", headers=auth))
    assert data["username"] == "admin"
    assert data["role"]


# --------------------------------------------------------------------------- inventory


def test_seeded_building_and_meter_exist(client, auth):
    buildings = _data(client.get("/api/v1/buildings", headers=auth))
    assert buildings["total"] >= 1
    assert buildings["items"][0]["name"]

    meters = _data(client.get("/api/v1/meters", headers=auth))
    assert meters["total"] >= 1
    assert meters["items"][0]["id"] == 101


def test_realtime_measurement_has_the_dashboard_fields(client, auth):
    data = _data(client.get("/api/v1/measurements/realtime?meter_id=101", headers=auth))
    assert data["meter_id"] == 101
    assert data["timestamp"]
    assert "total_power_kw" in data
    assert "phase_a" in data


def test_five_appliances_are_seeded(client, auth):
    data = _data(client.get("/api/v1/appliances?meter_id=101", headers=auth))
    assert data["total"] == 5
    assert {item["type"] for item in data["items"]} == EXPECTED_APPLIANCES


def test_appliance_usage_is_internally_consistent(client, auth):
    appliances = _data(client.get("/api/v1/appliances?meter_id=101", headers=auth))
    for appliance in appliances["items"]:
        usage = _data(client.get(f"/api/v1/appliances/{appliance['id']}/usage", headers=auth))
        assert isinstance(usage["available"], bool)
        if not usage["available"]:
            # nothing to report -> zero energy rather than a fabricated value
            assert usage["energy_kwh"] == 0.0
        else:
            assert usage["energy_kwh"] >= 0.0


# --------------------------------------------------------------------------- disaggregation


def test_disaggregation_result_shape_and_heuristic_fallback(client, auth):
    data = _data(client.get(f"/api/v1/disaggregation/result?{_window()}", headers=auth))
    assert data["backend"] == "heuristic"
    assert data["model_version"] == "heuristic"
    assert len(data["appliances"]) == 5
    assert data["mains_series"]
    assert data["start"].endswith("Z") and data["end"].endswith("Z")
    for appliance in data["appliances"]:
        assert appliance["type"] in EXPECTED_APPLIANCES
        assert appliance["energy_kwh"] >= 0.0
        assert isinstance(appliance["state"], bool)
        assert appliance["threshold_w"] >= 0.0


def test_disaggregation_result_is_cached(client, auth):
    query = _window(hours=3)
    first = _data(client.get(f"/api/v1/disaggregation/result?{query}", headers=auth))
    second = _data(client.get(f"/api/v1/disaggregation/result?{query}", headers=auth))
    # a cache hit replays the stored payload, including its inference time
    assert first["inference_ms"] == second["inference_ms"]
    assert first["model_version"] == second["model_version"]


def test_disaggregation_result_rejects_an_inverted_range(client, auth):
    query = urllib.parse.urlencode(
        {
            "meter_id": 101,
            "start": "2026-01-02T00:00:00Z",
            "end": "2026-01-01T00:00:00Z",
        }
    )
    response = client.get(f"/api/v1/disaggregation/result?{query}", headers=auth)
    assert response.status_code != 200
    assert response.json()["data"] is None


def test_disaggregation_overview_reports_all_devices(client, auth):
    data = _data(client.get("/api/v1/disaggregation/overview?meter_id=101", headers=auth))
    assert data["totalDevices"] == 5
    for key in ("mainsPower", "activeDevices", "f1Score", "eventF1", "latency"):
        assert key in data


# --------------------------------------------------------------------------- analytics


def test_analytics_energy_has_a_positive_total(client, auth):
    data = _data(client.get("/api/v1/analytics/energy?meter_id=101", headers=auth))
    assert data["totalKWh"] > 0
    assert isinstance(data["breakdown"], list)
    assert data["tariff"] > 0


def test_analytics_reports_exposes_radar_dimensions(client, auth):
    data = _data(client.get("/api/v1/analytics/reports", headers=auth))
    assert [indicator["name"] for indicator in data["indicators"]] == [
        "State F1",
        "Event F1",
        "Precision",
        "Recall",
        "SAE Score",
    ]
    assert {series["key"] for series in data["series"]} == {"baseline", "proposed"}
    for series in data["series"]:
        assert len(series["value"]) == 5
        assert all(0 <= value <= 100 for value in series["value"])
    assert isinstance(data["per_appliance"], list)


def test_analytics_metrics_reports_the_engine(client, auth):
    data = _data(client.get("/api/v1/analytics/metrics", headers=auth))
    assert data["engine"]["backend"] == "heuristic"
    assert "rows" in data


def test_analytics_settings_roundtrip(client, auth):
    data = _data(client.get("/api/v1/analytics/settings", headers=auth))
    assert data["power_limit_w"] > 0
    assert data["tariff_cny_per_kwh"] > 0


def test_alerts_are_seeded(client, auth):
    data = _data(client.get("/api/v1/analytics/alerts?building_id=1", headers=auth))
    assert data["total"] >= 1
    assert data["total"] == len(data["items"])
    assert data["items"][0].get("title_en")


def test_whited_dataset_card_degrades_without_a_model_directory(client, auth):
    data = _data(client.get("/api/v1/datasets/whited", headers=auth))
    # the card reads ml/checkpoints, which is empty in CI
    assert data["available"] is False
    assert "hint" in data


# --------------------------------------------------------------------------- schema


def test_openapi_document_is_served_with_the_documented_path_count(client):
    spec = client.get("/openapi.json").json()
    assert spec["info"]["title"] == "Building-Level NILM System API"
    assert len(spec["paths"]) == 38


def test_unknown_route_is_404(client):
    assert client.get("/api/v1/does-not-exist").status_code == 404
