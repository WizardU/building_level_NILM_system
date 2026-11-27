# Checkpoints index

> Binary `.pt`, `.onnx`, `.joblib` files are **gitignored**. The tracked JSON/CSV files are the evidence.
> Midterm M2 training/ONNX is U SENGPAN's; W5+ improvements are Yang Yifei's. See
> `HANDOFF/ALGORITHM_PROVISIONAL.md`.

## Production demo (attention + MSE)

| File | Used by | Notes |
|---|---|---|
| `{appliance}_attention.onnx` | FastAPI / ONNX Runtime | 5 files; current deployed variant |
| `{appliance}_attention.json` | model metadata | stats, threshold, params |
| `{appliance}_baseline.onnx` | comparison only | 5 files; not the deployed path |

`appliance` ∈ `fridge`, `kettle`, `microwave`, `dishwasher`, `washing_machine`.

## Ablation / provisional artifacts (not deployed)

| Pattern | Purpose |
|---|---|
| `*_baseline_mse.pt`, `*_attention_mse.pt`, `*_dilated_mse.pt` | 3-model / loss ablation |
| `*_dilated.pt` | dilated-only, weighted Huber |
| `microwave_attention_wmse25.pt` | 25× positive-weighted microwave experiment |
| `ablation_metrics.json/csv` | all test-set rows (MSE + weighted Huber) |
| `loss_ablation.json` | 2×2 summary |
| `cross_house_house2.json` | house1 → house2 test |
| `metrics_ci.json` | block bootstrap CI |
| `training_runs.json` / `training_runs_mse.json` | per-epoch histories |
| `whited_metrics.json` / `whited_index.json` | WHITED RF baseline |

## Reproduction warning

- The local data (`data/processed`) is not the official M1 output.
- **The report's official midterm numbers are 8-epoch** (10.45 W attention /
  12.45 W baseline, seed 42, MSE). The 3-epoch run was the initial quick check,
  kept only as history; it was superseded once the 8-epoch run was inspected for
  convergence. See `HANDOFF/REPORT_CORRECTION.md` and `HANDOFF/EVIDENCE_AUDIT.md`
  for the exact locations that were replaced.
- Do not mix 3-epoch and 8-epoch numbers, and do not compare a single-seed number
  with a multi-seed mean — see `COMPARABILITY.md`.
- If `*.onnx` is missing, `/readyz` falls back to `heuristic`; do not claim ONNX.
- **Portable-package gap (2026-11-27 audit):** only the five deployed
  `*_attention.onnx` are shipped. The five `*_baseline.onnx` (comparison-only)
  and every `*.pt` were **not** copied, so the original baseline weights cannot
  be recovered from this package; retrain with
  `train.train_seeds` and export with `export.build_manifest` if they are needed.
