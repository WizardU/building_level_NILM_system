"""Aggregate the four-dataset system training run into one system-level report.

Reads the per-dataset result files produced by:
  * ml/checkpoints/system/ukdale/seed_runs.json   (UK-DALE, disaggregation)
  * ml/checkpoints/system/redd/seed_runs.json     (REDD, cross-building disaggregation)
  * ml/checkpoints/plaid_metrics.json             (PLAID, classification)
  * ml/checkpoints/whited_metrics.json            (WHITED, classification)

and writes:
  * ml/checkpoints/system/system_metrics.json
  * docs/SYSTEM_TRAINING_<date>.md  with the provenance-labelled tables

This is a pipeline-validation run (single seed), not a results table: every
entry is tagged with its dataset / task / protocol / commit / machine.

Usage (from NILM/ml):
    .venv\\Scripts\\python.exe ..\\scripts\\system_report.py --commit <hash>
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CKPT = ROOT / "ml" / "checkpoints"
OUT_JSON = CKPT / "system" / "system_metrics.json"
DOCS = ROOT.parent / "docs"


def macro(rows: list[dict], model: str, keys: tuple[str, ...]) -> dict[str, float] | None:
    subset = [r for r in rows if r.get("model") == model and not r.get("collapsed")]
    if not subset:
        return None
    return {key: statistics.fmean(r[key] for r in subset) for key in keys}


def load_runs(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--commit", default="88dd589")
    args = parser.parse_args()

    ukdale = load_runs(CKPT / "system" / "ukdale" / "seed_runs.json")
    redd = load_runs(CKPT / "system" / "redd" / "seed_runs.json")
    def newest(*names: str) -> Path:
        for name in names:
            path = CKPT / name
            if path.exists():
                return path
        raise SystemExit(f"missing any of {names}")

    plaid = json.loads(
        newest("plaid_metrics_retrained_2026-11-29.json", "plaid_metrics.json").read_text(encoding="utf-8")
    )
    whited = json.loads(
        newest("whited_metrics_retrained_2026-11-29.json", "whited_metrics.json").read_text(encoding="utf-8")
    )

    provenance = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "machine": f"{platform.node()} ({platform.system()} {platform.machine()})",
        "commit": args.commit,
        "protocol": "8 epochs, 1 seed (42), f1 selection, MSE",
        "scope": "pipeline validation over four datasets; not a results table",
    }

    out: dict = {"provenance": provenance, "datasets": {}}

    for name, rows, note in (
        ("ukdale", ukdale, "UK-DALE House 1, chronological 70/15/15, 13,013 test windows"),
        ("redd", redd, "REDD cross-building split (train 1-4 / val 5 / test 6), 3 appliances"),
    ):
        entry: dict = {
            "task": "disaggregation",
            "note": note,
            "runs": len(rows),
            "collapsed": sum(1 for r in rows if r.get("collapsed")),
            "models": {},
        }
        for model in ("baseline", "attention", "dilated"):
            stats = macro(rows, model, ("mae", "rmse", "sae", "state_f1", "event_f1"))
            if stats:
                entry["models"][model] = {k: round(v, 4) for k, v in stats.items()}
        out["datasets"][name] = entry

    plaid_test = plaid.get("test", {})
    whited_best = (whited.get("models") or {}).get(whited.get("best_model", "random_forest"), {})
    out["datasets"]["plaid"] = {
        "task": "classification (load identification)",
        "note": "PLAID 2017 grouped split, zero model-leakage",
        "runs": 1,
        "top1": plaid_test.get("top1", plaid.get("top1")),
        "top3": plaid_test.get("top3", plaid.get("top3")),
        "macro_f1": plaid_test.get("macro_f1", plaid.get("macro_f1")),
        "classes": len(plaid.get("classes", [])),
    }
    out["datasets"]["whited"] = {
        "task": "classification (appliance identification)",
        "note": "WHITED v1.1, 20 held-out physical devices, 19 handcrafted features; retrained from the cached feature matrix, top-3 identical to the frozen run and top-1 differs by 2 of 195 predictions",
        "runs": 1,
        "top1": whited_best.get("accuracy"),
        "top3": whited_best.get("top3_accuracy"),
        "macro_f1": whited_best.get("macro_f1"),
        "classes": whited.get("classes"),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")

    lines = [
        "# Four-dataset system training (pipeline validation)",
        "",
        f"**Generated:** {provenance['generated_at']}  ",
        f"**Machine:** {provenance['machine']}  ",
        f"**Commit:** `{args.commit}`  ",
        f"**Protocol:** {provenance['protocol']}  ",
        f"**Scope:** {provenance['scope']}",
        "",
        "| Dataset | Task | Protocol | Key metrics |",
        "|---|---|---|---|",
    ]
    for name in ("ukdale", "redd"):
        entry = out["datasets"][name]
        cells = []
        for model in ("baseline", "attention", "dilated"):
            stats = entry["models"].get(model)
            if stats:
                cells.append(
                    f"{model}: MAE {stats['mae']:.2f} W / Event F1 {stats['event_f1']:.3f}"
                )
        lines.append(
            f"| {name.upper()} | disaggregation | {entry['note']} | "
            + "; ".join(cells)
            + f" (collapsed {entry['collapsed']}/{entry['runs']}) |"
        )
    for name in ("plaid", "whited"):
        entry = out["datasets"][name]
        lines.append(
            f"| {name.upper()} | {entry['task']} | {entry['note']} | "
            f"top-1 {entry['top1']} / top-3 {entry['top3']} / macro-F1 {entry['macro_f1']} |"
        )

    lines += [
        "",
        "> Single seed, one epoch budget, no averaging: this proves the four-dataset "
        "pipeline runs end-to-end. It is **not** an evidence table and must not be "
        "quoted as a result; see ALGORITHM_PROTOCOL.md for the registered protocol.",
        "",
        f"Raw files: `ml/checkpoints/system/{{ukdale,redd}}/seed_runs.json`, "
        f"`ml/checkpoints/plaid_metrics_retrained_2026-11-29.json`, "
        f"`ml/checkpoints/whited_metrics_retrained_2026-11-29.json` (the frozen "
        f"`plaid_metrics.json` / `whited_metrics.json` are kept unchanged as the midterm evidence).",
    ]
    DOCS.mkdir(parents=True, exist_ok=True)
    doc_path = DOCS / f"SYSTEM_TRAINING_{datetime.now():%Y-%m-%d}.md"
    doc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"wrote {OUT_JSON}")
    print(f"wrote {doc_path}")
    print()
    print("\n".join(lines[6:]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


