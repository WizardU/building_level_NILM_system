"""Compute the UK-DALE House 1 residual composition on the mains timeline.

Simple per-channel means are biased because several channels only record
intermittently (e.g. meter 22 has 134k rows over four years). This script
resamples every channel onto the mains 6 s grid with the same cleaning rules
used by `ml/preprocess/ukdale.py`, then reports:

  * mains mean power, sum of the five target appliances, residual
  * per-channel contribution and cumulative coverage
  * how much coverage adding the next classes would buy

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe ..\\scripts\\ukdale_channel_usage.py
"""

from __future__ import annotations

import ast
import json
import pickle
import sys
from pathlib import Path

import h5py
import hdf5plugin  # noqa: F401  (registers the Blosc filter)
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
H5 = ROOT / "data" / "raw" / "ukdale.h5"
OUT = ROOT / "data" / "processed" / "ukdale_house1_channel_usage.json"

sys.path.insert(0, str(ROOT / "ml"))
from preprocess.ukdale import _read_channel  # noqa: E402

START = pd.Timestamp("2014-01-01 00:00:00", tz="UTC")
END = pd.Timestamp("2014-07-01 00:00:00", tz="UTC")
PERIOD_S = 6
TARGETS = {12: "fridge", 10: "kettle", 13: "microwave", 6: "dishwasher", 5: "washing_machine"}





def main() -> int:
    with h5py.File(H5, "r") as handle:
        elec = handle["building1"]["elec"]
        meta = pickle.loads(handle["building1"].attrs["metadata"], encoding="latin1")
        apps, em = meta["appliances"], meta["elec_meters"]

        meter_to_name: dict[int, str] = {}
        for appliance in apps:
            if appliance.get("fuel") in ("natural gas", "gas"):
                continue
            meters = appliance.get("meters")
            if isinstance(meters, str):
                try:
                    meters = ast.literal_eval(meters)
                except (ValueError, SyntaxError):
                    meters = []
            for meter in meters or []:
                meter_to_name.setdefault(
                    int(meter),
                    appliance.get("original_name") or appliance.get("type") or "?",
                )

        mains_raw = _read_channel(handle, 1, 1, START, END)
        mains = mains_raw.resample(f"{PERIOD_S}s").mean()
        index = mains.index

        channels = []
        for key in sorted((k for k in elec.keys() if k.startswith("meter")), key=lambda k: int(k[5:])):
            meter = int(key[5:])
            if meter == 1 or "table" not in elec[key]:
                continue
            try:
                series = _read_channel(handle, 1, meter, START, END)
            except (KeyError, OSError, ValueError):
                continue
            if series.empty:
                continue
            aligned = (
                series.resample(f"{PERIOD_S}s")
                .mean()
                .reindex(index)
                .ffill(limit=100)
                .fillna(0.0)
            )
            info = em.get(meter) or em.get(str(meter)) or {}
            channels.append(
                {
                    "meter": meter,
                    "name": meter_to_name.get(meter, "?"),
                    "device": info.get("device_model", ""),
                    "mean_w": float(aligned.mean()),
                    "apparent": bool(info.get("site_meter", False)),
                }
            )

    mains_mean = float(mains.mean())
    target_sum = sum(c["mean_w"] for c in channels if c["meter"] in TARGETS)
    sub_sum = sum(c["mean_w"] for c in channels)
    residual = mains_mean - target_sum

    channels.sort(key=lambda c: -c["mean_w"])
    cumulative = 0.0
    for channel in channels:
        cumulative += channel["mean_w"]
        channel["share_pct"] = round(100 * channel["mean_w"] / mains_mean, 2)
        channel["cumulative_pct"] = round(100 * cumulative / mains_mean, 2)

    payload = {
        "period": f"{START.date()} .. {END.date()}",
        "mains_mean_w": round(mains_mean, 2),
        "target5_sum_w": round(target_sum, 2),
        "target5_coverage_pct": round(100 * target_sum / mains_mean, 2),
        "residual_w": round(residual, 2),
        "residual_pct": round(100 * residual / mains_mean, 2),
        "all_submeters_sum_w": round(sub_sum, 2),
        "note": "all channels resampled onto the mains 6 s grid, ffill<=100 steps, zero-filled",
        "channels": channels,
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"mains {mains_mean:.1f} W | target5 {target_sum:.1f} W ({100*target_sum/mains_mean:.1f}%) | "
          f"residual {residual:.1f} W ({100*residual/mains_mean:.1f}%)")
    print(f"all sub-meters summed {sub_sum:.1f} W")
    print()
    print(f"{'meter':>5}{'appliance':28}{'W':>9}{'share%':>8}{'cum%':>7}")
    for channel in channels[:22]:
        tag = "  <-- target" if channel["meter"] in TARGETS else ""
        print(f"{channel['meter']:>5}{channel['name'][:26]:28}{channel['mean_w']:>9.1f}"
              f"{channel['share_pct']:>8.2f}{channel['cumulative_pct']:>7.2f}{tag}")
    print(f"\nwrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


