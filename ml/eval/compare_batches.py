"""Compare two seed batches side by side (package data vs full-history v2).

Each batch is a ``seed_runs.json`` produced by ``train.train_seeds``. For every
appliance the comparison reports the baseline and attention test MAE (mean over
the batch's seeds), the per-appliance reduction, and the macro figures, then
prints the decision rule used for the v2 pilot:

* mean per-appliance reduction **>= 8 %** -> data volume is the bottleneck, the
  3070 full-history run is worth it;
* **<= 6 %** -> it is not, pivot to model/loss work.

Usage (from NILM/ml):

    .venv\\Scripts\\python.exe -m eval.compare_batches ^
        --reference ..\\ml\\checkpoints\\seeds_swa5\\seed_runs.json ^
        --candidate ..\\ml\\checkpoints\\seeds_v2\\seed_runs.json ^
        --out ..\\ml\\checkpoints\\v2_vs_package.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from preprocess.config import APPLIANCES

GOOD, BAD = 8.0, 6.0


def load_batch(path: Path) -> dict:
    rows = json.loads(path.read_text(encoding="utf-8"))
    collapsed = [r for r in rows if r.get("collapsed")]
    rows = [r for r in rows if not r.get("collapsed")]
    table: dict[tuple[str, str], list[float]] = {}
    for row in rows:
        table.setdefault((row["appliance"], row["model"]), []).append(float(row["mae"]))
    seeds = sorted({row["seed"] for row in rows})
    return {"table": table, "seeds": seeds, "rows": rows, "collapsed": collapsed}


def summarise(batch: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for appliance in APPLIANCES:
        base = batch["table"].get((appliance, "baseline"))
        att = batch["table"].get((appliance, "attention"))
        if not base or not att:
            continue
        base_mean, att_mean = float(np.mean(base)), float(np.mean(att))
        out[appliance] = {
            "baseline": base_mean,
            "attention": att_mean,
            "baseline_sd": float(np.std(base, ddof=1)) if len(base) > 1 else 0.0,
            "attention_sd": float(np.std(att, ddof=1)) if len(att) > 1 else 0.0,
            "reduction_pct": 100 * (1 - att_mean / base_mean),
            "n_seeds": len(base),
        }
    return out


def macro(summary: dict[str, dict]) -> dict:
    reductions = [v["reduction_pct"] for v in summary.values()]
    base = float(np.mean([v["baseline"] for v in summary.values()]))
    att = float(np.mean([v["attention"] for v in summary.values()]))
    return {
        "per_appliance_mean": float(np.mean(reductions)),
        "aggregate": 100 * (1 - att / base),
        "baseline_macro": base,
        "attention_macro": att,
        "n_appliances": len(summary),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", required=True, help="seed_runs.json of the packaged-data batch")
    parser.add_argument("--candidate", required=True, help="seed_runs.json of the v2 batch")
    parser.add_argument("--reference-label", default="package (5 seeds)")
    parser.add_argument("--candidate-label", default="v2 full history")
    parser.add_argument("--out", default=None, help="optional markdown output path")
    args = parser.parse_args()

    reference = load_batch(Path(args.reference))
    candidate = load_batch(Path(args.candidate))
    for label, batch in ((args.reference_label, reference), (args.candidate_label, candidate)):
        if batch.get("collapsed"):
            print(f"{label}: {len(batch['collapsed'])} collapsed run(s) excluded from the averages")
    ref_summary = summarise(reference)
    cand_summary = summarise(candidate)
    if not ref_summary or not cand_summary:
        raise SystemExit("one of the batches has no comparable appliances")
    ref_macro = macro(ref_summary)
    cand_macro = macro(cand_summary)

    lines = [
        f"# {args.candidate_label} vs {args.reference_label}",
        "",
        f"Reference seeds: {reference['seeds']}  |  candidate seeds: {candidate['seeds']}",
        "",
        f"| appliance | {args.reference_label} baseline | {args.reference_label} attention | Δ% | "
        f"{args.candidate_label} baseline | {args.candidate_label} attention | Δ% |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for appliance in APPLIANCES:
        if appliance not in ref_summary or appliance not in cand_summary:
            continue
        r, c = ref_summary[appliance], cand_summary[appliance]
        lines.append(
            f"| {appliance} | {r['baseline']:.2f} | {r['attention']:.2f} | {r['reduction_pct']:+.1f} | "
            f"{c['baseline']:.2f} | {c['attention']:.2f} | {c['reduction_pct']:+.1f} |"
        )
    lines += [
        f"| **macro (mean of per-appliance)** | {ref_macro['baseline_macro']:.2f} | "
        f"{ref_macro['attention_macro']:.2f} | **{ref_macro['per_appliance_mean']:+.1f}** | "
        f"{cand_macro['baseline_macro']:.2f} | {cand_macro['attention_macro']:.2f} | "
        f"**{cand_macro['per_appliance_mean']:+.1f}** |",
        "",
        f"Aggregate-mean reduction: {args.reference_label} {ref_macro['aggregate']:+.2f} %, "
        f"{args.candidate_label} {cand_macro['aggregate']:+.2f} %.",
        "",
    ]

    mean = cand_macro["per_appliance_mean"]
    if mean >= GOOD:
        verdict = (
            f"**Decision: invest in the 3070 run.** {args.candidate_label} reaches "
            f"{mean:+.1f} % (threshold {GOOD:.0f} %): data volume is the bottleneck."
        )
    elif mean <= BAD:
        verdict = (
            f"**Decision: do not spend the GPU hours yet.** {args.candidate_label} is only "
            f"{mean:+.1f} % (threshold {BAD:.0f} %): the bottleneck is the model/loss, not the data."
        )
    else:
        verdict = (
            f"**Decision: borderline.** {args.candidate_label} is {mean:+.1f} % (between "
            f"{BAD:.0f} % and {GOOD:.0f} %); run more seeds before committing the 3070 time."
        )
    lines += [verdict, ""]

    text = "\n".join(lines)
    print(text)
    if args.out:
        out = Path(args.out)
        out.write_text(text, encoding="utf-8")
        payload = {
            "reference": {"label": args.reference_label, "summary": ref_summary, "macro": ref_macro},
            "candidate": {"label": args.candidate_label, "summary": cand_summary, "macro": cand_macro},
            "verdict": verdict.replace("**", ""),
        }
        out.with_suffix(".json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"wrote {out} and {out.with_suffix('.json')}")


if __name__ == "__main__":
    main()
