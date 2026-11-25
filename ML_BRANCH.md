# feat/ml-midterm — midterm ML training and evaluation

**Owner:** U SENGPAN (USP)  
**Base:** `main` (`0b56e83`, after backend/mobile merge)  
**Branch:** `feat/ml-midterm`  
**Tag:** `v0.1-ml-midterm`  
**Scope:** midterm M2 training, evaluation, ONNX export code and metric JSON.  
**Future improvements:** Yang Yifei (`feat/ml-improvements`, W5+).

## What is in this branch

```text
ml/models/          Seq2Point baseline / dilated / attention
ml/train/           training loop, loss variants, per-epoch history
ml/eval/            MAE/RMSE/SAE/state/event F1, cross-house, bootstrap CI
ml/inference/       ONNX Runtime inference wrapper used by backend
ml/export/          ONNX export helpers
ml/preprocess/      local UK-DALE fallback reader (NOT official M1)
ml/checkpoints/     metrics JSON/CSV + model metadata; no .pt/.onnx
MODEL_EVIDENCE.md   8-epoch results, loss ablation, cross-house, CI
ML_BRANCH.md        this file
```

## Current evidence: 8 epoch

All current run histories are 8 steps:

- `training_runs_mse.json`: 15 runs × 8
- `attention_mse_runs.json`: 5 × 8
- `dilated_mse_runs.json`: 5 × 8
- `training_runs.json`: 10 × 8
- `loss_ablation_runs.json`: 5 × 8

Canonical test means:

| Model | MAE | RMSE | State F1 | Event F1 |
|---|---:|---:|---:|---:|
| Baseline | 12.45 W | 62.92 W | **0.790** | 0.789 |
| Dilated | 12.99 W | 64.11 W | 0.733 | 0.786 |
| Attention | **10.45 W** | **62.25 W** | 0.762 | **0.797** |

The Progress Report's 3-epoch text is stale. See `HANDOFF/EVIDENCE_AUDIT.md` and
`HANDOFF/REPORT_CORRECTION.md` for the exact replacements.

## What is intentionally not committed

- `data/` raw and processed datasets (GB scale)
- `*.pt`, `*.onnx`, `*.joblib`, `whited_features.npz`
- `report_build/` figures and local logs
- `.venv/`, `node_modules/`, databases

ONNX models are delivery artifacts, not source. If a reviewer needs to run the
backend with ONNX, provide the five `{appliance}_attention.onnx` files as release
assets or Git LFS, not as a normal commit.

## Run

```powershell
cd ml
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# training (requires data/processed from the M1 pipeline)
python -m train.train_one --appliance fridge --model attention --epochs 8

# evaluation
python -m eval.evaluate
```

`ml/preprocess/` is a local fallback copy, not Jin's official M1 pipeline. Replace
it with the official `preprocessing/` output before final experiments.

## Ownership

Midterm M2 training/ONNX/WHITED RF = **U SENGPAN (USP)**.  
W5+ improvements (3-seed, early stopping, REDD/PLAID, WHITED CNN) = **Yang Yifei**.
