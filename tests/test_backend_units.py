"""Unit tests for the backend energy integration and model-metrics services."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.config import settings
from app.services import metrics as metrics_service
from app.services.energy import coverage, energy_kwh
from app.services.inference import integrate_kwh

T0 = datetime(2026, 1, 1, 0, 0, 0)


# --------------------------------------------------------------------------- integration


def test_integrate_kwh_uses_the_real_interval():
    # 3.6 kW held for one second is exactly 0.001 kWh
    power = [3600.0, 3600.0]
    times = [T0, T0 + timedelta(seconds=1)]
    assert integrate_kwh(power, times) == pytest.approx(0.001)


def test_integrate_kwh_ignores_the_last_sample():
    power = [3600.0, 3600.0, 3600.0]
    times = [T0, T0 + timedelta(seconds=1), T0 + timedelta(seconds=2)]
    assert integrate_kwh(power, times) == pytest.approx(0.002)


def test_integrate_kwh_clips_long_gaps_to_sixty_seconds():
    power = [1000.0, 1000.0]
    times = [T0, T0 + timedelta(hours=2)]
    assert integrate_kwh(power, times) == pytest.approx(1000.0 * 60 / 3.6e6)


def test_integrate_kwh_requires_two_samples():
    assert integrate_kwh([], []) == 0.0
    assert integrate_kwh([1000.0], [T0]) == 0.0


# --------------------------------------------------------------------------- DB-backed energy


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    models.Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    db = factory()
    try:
        yield db
    finally:
        db.close()


def _seed_measurements(db, power_values, meter_id=1, step_s=1):
    for index, power in enumerate(power_values):
        db.add(
            models.Measurement(
                meter_id=meter_id,
                timestamp=T0 + timedelta(seconds=index * step_s),
                power_w=float(power),
            )
        )
    db.commit()


def test_energy_kwh_matches_the_same_integration(session):
    _seed_measurements(session, [3600.0, 3600.0, 3600.0])
    value = energy_kwh(session, 1, T0, T0 + timedelta(seconds=10))
    assert value == pytest.approx(0.002)


def test_energy_kwh_returns_zero_without_enough_rows(session):
    _seed_measurements(session, [3600.0])
    assert energy_kwh(session, 1, T0, T0 + timedelta(seconds=10)) == 0.0
    assert energy_kwh(session, 99, T0, T0 + timedelta(seconds=10)) == 0.0


def test_coverage_reports_samples_against_expected(session):
    _seed_measurements(session, [10.0] * 5)
    result = coverage(session, 1, T0, T0 + timedelta(seconds=10))
    assert result["samples"] == 5
    assert result["expected_1hz"] == 10
    assert result["coverage"] == pytest.approx(0.5)


# --------------------------------------------------------------------------- metrics service


def _write_ablation(directory, rows):
    (directory / "ablation_metrics.json").write_text(json.dumps(rows), encoding="utf-8")


def test_metrics_service_normalises_both_schemas():
    old = metrics_service._normalize({"f1": 0.5, "accuracy": 0.9})
    assert old["state_f1"] == 0.5
    assert old["state_accuracy"] == 0.9
    new = metrics_service._normalize({"state_f1": 0.7, "event_f1": 0.6})
    assert new["state_f1"] == 0.7
    assert new["event_f1"] == 0.6


def test_metrics_service_prefers_mse_rows(work_dir, monkeypatch):
    _write_ablation(
        work_dir,
        [
            {"appliance": "kettle", "model": "attention", "loss": "weighted_huber", "event_f1": 0.1,
             "state_f1": 0.1, "mae": 1.0, "samples": 10},
            {"appliance": "kettle", "model": "attention", "loss": "mse", "event_f1": 0.8,
             "state_f1": 0.8, "mae": 2.0, "samples": 10},
        ],
    )
    monkeypatch.setattr(settings, "model_dir", str(work_dir))
    rows = metrics_service._canonical_rows()
    assert len(rows) == 1
    assert rows[0]["loss"] == "mse"
    assert rows[0]["event_f1"] == 0.8


def test_metrics_service_summary_without_models_is_empty(work_dir, monkeypatch):
    monkeypatch.setattr(settings, "model_dir", str(work_dir))
    summary = metrics_service.as_summary()
    assert summary["rows"] == []
    assert summary["models"] == []
    assert summary["samples"] == 0


def test_metrics_service_average_over_appliances(work_dir, monkeypatch):
    _write_ablation(
        work_dir,
        [
            {"appliance": "kettle", "model": "attention", "loss": "mse", "event_f1": 0.8,
             "state_f1": 0.6, "mae": 2.0, "sae": 0.1, "samples": 100},
            {"appliance": "fridge", "model": "attention", "loss": "mse", "event_f1": 0.4,
             "state_f1": 0.2, "mae": 4.0, "sae": 0.3, "samples": 100},
        ],
    )
    monkeypatch.setattr(settings, "model_dir", str(work_dir))
    average = metrics_service.average("attention")
    assert average["event_f1"] == pytest.approx(0.6)
    assert average["mae"] == pytest.approx(3.0)
    assert metrics_service.model_names() == ["attention"]
    assert metrics_service.as_summary()["samples"] == 100
