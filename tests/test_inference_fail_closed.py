"""C5: the disaggregation service fails closed without a loadable model.

The backend used to fall back to a power-band heuristic that fabricates
appliance series. That path is now opt-in only (`ALLOW_HEURISTIC=1`, used by the
API smoke tests); production and demos must show 503 instead of invented data.
"""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pytest


class _Row:
    def __init__(self, timestamp: datetime, power_w: float) -> None:
        self.timestamp = timestamp
        self.power_w = power_w


class _Query:
    def __init__(self, items: list) -> None:
        self.items = items

    def filter(self, *args, **kwargs):
        return self

    def filter_by(self, *args, **kwargs):
        return self

    def order_by(self, *args, **kwargs):
        return self

    def first(self):
        return self.items[0] if self.items else None

    def all(self):
        return self.items


class _DB:
    def __init__(self, rows: list) -> None:
        self.rows = rows

    def query(self, model):
        from app import models

        return _Query(self.rows if model is models.Measurement else [])

    def add(self, _obj) -> None:
        return None

    def commit(self) -> None:
        return None


def _make_service(monkeypatch, tmp_path, allow_heuristic: bool):
    from app.services import inference as module

    empty = tmp_path / "no-models"
    empty.mkdir(exist_ok=True)
    monkeypatch.setattr(module.settings, "model_dir", str(empty), raising=False)
    monkeypatch.setattr(module.settings, "allow_heuristic", allow_heuristic, raising=False)
    return module, module.DisaggregationService()


def test_service_reports_unavailable(monkeypatch, tmp_path):
    module, service = _make_service(monkeypatch, tmp_path, allow_heuristic=False)
    assert service.engine is None
    assert service.backend == "unavailable"
    assert service.status()["allow_heuristic"] is False


def test_run_raises_instead_of_fabricating(monkeypatch, tmp_path):
    module, service = _make_service(monkeypatch, tmp_path, allow_heuristic=False)
    start = datetime(2024, 1, 1)
    rows = [_Row(start + timedelta(seconds=6 * i), 100.0) for i in range(700)]
    with pytest.raises(module.InferenceUnavailable):
        service.run(_DB(rows), 1, start, start + timedelta(hours=2))


def test_heuristic_requires_explicit_opt_in(monkeypatch, tmp_path):
    _module, service = _make_service(monkeypatch, tmp_path, allow_heuristic=True)
    assert service.backend == "heuristic"
    series = service._heuristic(np.full(10, 500.0, dtype=np.float32))
    assert set(series) == {"fridge", "kettle", "dishwasher", "microwave", "washing_machine"}
