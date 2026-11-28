"""Compute REDD per-building channel composition on a 6 s grid.

Motivation: UK-DALE House 1 shows that 54 % of the "unmodelled residual" is load
that is already metered but has no model class. REDD has richer per-building
sub-metering (lighting circuits, socket circuits, oven, washer-dryer...), so the
same question applies: how much of each building's mains is covered by the four
target appliances, and what would adding the next classes buy?

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe ..\\scripts\\redd_channel_usage.py
"""

from __future__ import annotations

import ast
import json
import pickle
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
H5 = ROOT / "data" / "raw" / "redd.h5"
OUT = ROOT / "data" / "processed" / "redd_building_usage.json"
PERIOD_S = 6
ALIASES = {
    "refrigerator": "fridge",
    "fridge": "fridge",
    "dishwaser": "dishwasher",
    "dishwasher": "dishwasher",
    "washer_dryer": "washing_machine",
    "washing_machine": "washing_machine",
    "microwave": "microwave",
}
TARGETS = {"fridge", "dishwasher", "microwave", "washing_machine"}


def read_series(handle: h5py.File, building: str, meter: int) -> pd.Series | None:
    key = f"/{building}/elec/meter{meter}"
    if key not in handle:
        return None
    group = handle[key]
    if "table" not in group:
        return None
    table = group["table"][:]
    index = pd.to_datetime(table["index"], unit="ns", utc=True)
    values = table["values_block_0"][:, 0].astype(np.float32)
    series = pd.Series(values, index=index)
    series = series[~series.index.duplicated(keep="last")]
    return series.clip(lower=0.0)


def parse_meters(value) -> list[int]:
    if isinstance(value, str):
        try:
            value = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            return []
    return [int(v) for v in (value or [])]


def main() -> int:
    buildings: dict = {}
    with h5py.File(H5, "r") as handle:
        for building_id in range(1, 7):
            building = f"building{building_id}"
            metadata = pickle.loads(handle[building].attrs["metadata"], encoding="latin1")
            appliances = metadata.get("appliances", [])
            meters = metadata.get("elec_meters", {})
            site_meters = [
                int(mid)
                for mid, info in meters.items()
                if isinstance(info, dict) and info.get("site_meter")
            ]
            meter_to_name: dict[int, str] = {}
            for appliance in appliances:
                name = appliance.get("original_name") or appliance.get("type") or "?"
                for meter in parse_meters(appliance.get("meters")):
                    meter_to_name.setdefault(meter, name)

            mains = None
            for meter in site_meters:
                series = read_series(handle, building, meter)
                if series is None or series.empty:
                    continue
                mains = series if mains is None else mains.add(series, fill_value=0.0)
            if mains is None or mains.empty:
                continue
            grid = mains.resample(f"{PERIOD_S}s").mean()
            grid_mean = float(grid.mean())

            channels = []
            for meter, name in meter_to_name.items():
                if meter in site_meters:
                    continue
                series = read_series(handle, building, meter)
                if series is None or series.empty:
                    continue
                aligned = (
                    series.resample(f"{PERIOD_S}s")
                    .mean()
                    .reindex(grid.index)
                    .ffill(limit=100)
                    .fillna(0.0)
                )
                channels.append({"meter": meter, "name": name, "mean_w": float(aligned.mean())})

            # several meters can belong to one appliance: merge by name
            merged: dict[str, float] = {}
            for channel in channels:
                merged[channel["name"]] = merged.get(channel["name"], 0.0) + channel["mean_w"]
            total_metered = sum(merged.values())
            target_sum = sum(v for k, v in merged.items() if ALIASES.get(k) in TARGETS)

            buildings[building] = {
                "mains_mean_w": round(grid_mean, 2),
                "metered_sum_w": round(total_metered, 2),
                "unmetered_w": round(grid_mean - total_metered, 2),
                "metered_pct": round(100 * total_metered / grid_mean, 2),
                "target_sum_w": round(target_sum, 2),
                "target_coverage_pct": round(100 * target_sum / grid_mean, 2),
                "appliances": sorted(
                    (
                        {"name": name, "mean_w": round(value, 2),
                         "share_pct": round(100 * value / grid_mean, 2)}
                        for name, value in merged.items()
                        if value > 0.05
                    ),
                    key=lambda item: -item["mean_w"],
                ),
            }

    OUT.write_text(json.dumps({"period_s": PERIOD_S, "buildings": buildings}, indent=2), encoding="utf-8")
    for building, data in buildings.items():
        print(f"{building}: mains {data['mains_mean_w']:.0f} W | metered {data['metered_sum_w']:.0f} W "
              f"| unmetered {data['unmetered_w']:+.0f} W | 4 targets {data['target_coverage_pct']:.1f}%")
        for appliance in data["appliances"][:8]:
            print(f"    {appliance['name'][:28]:30}{appliance['mean_w']:>8.1f} W{appliance['share_pct']:>8.1f}%")
        print()
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

