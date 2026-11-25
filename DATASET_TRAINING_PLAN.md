# Dataset and training plan — after UK-DALE

> **Status update 2026-11-25:** REDD (`data/raw/redd.h5`, 401 MB) and the PLAID release
> (`data/raw/PLAID.zip` → `data/raw/plaid/`, 1793 CSV records = 1074 PLAID-2014 + 719 PLAID-2017)
> are now available locally. A PLAID loader that fixes the course script's truncation and
> model-group leakage is implemented in `ml/preprocess/plaid.py`; see
> `data/processed/plaid/manifest_plaid.json`. REDD still needs `ml/preprocess/redd.py`
> (the course-repo script is a demo, not a training loader).

## 1. Current assets

| Dataset | Local path | Size | Role | Status |
|---|---|---|---|---|
| UK-DALE | `data/raw/ukdale.h5` | 5.9 GB | primary train/eval + replay | ready |
| WHITED | `data/raw/whited/` | 0.22 GB, 994 files | high-frequency transient classification | ready |
| REDD | `data/raw/redd.h5` | 401 MB (processed NILMTK HDF5) | second low-frequency dataset + cross-dataset test | **ready (verify MD5)** |
| PLAID | `data/raw/plaid/2017/2017/` | 2.62 GB, 1793 CSV | plug-load identification (11 classes) | **ready (loader in `ml/preprocess/plaid.py`)** |

Free disk at the time of writing: about 138 GB. The existing UK-DALE zip is a duplicate; it can be deleted after the HDF5 is verified.

## 2. Download order

1. **REDD first** — it is the only other low-frequency dataset that can be used for Seq2Point training/cross-dataset evaluation.
2. **PLAID second** — it is a high-frequency transient dataset; use it for the appliance-identification branch, not for 599-point disaggregation.
3. Do not re-download UK-DALE or WHITED.

### REDD

Official page: <http://redd.csail.mit.edu/> (request/agreement).

Processed NILMTK HDF5 (CC BY 4.0): <https://zenodo.org/records/13917372>

- File: `redd.h5` (401.3 MB) — **already downloaded to `data/raw/redd.h5` on 2026-11-25**
- MD5 on Zenodo page: `c29567f642a514cec76eba9bc302dfc5` — verify before training
- Do not substitute a random Kaggle mirror for the thesis numbers.

### PLAID

The downloaded `PLAID.zip` (662.9 MB) contains `2017.zip`, `meta_2017.json` and `meta_2014.json`.
Extract to `data/raw/plaid/` (done: `data/raw/plaid/2017/2017/*.csv`).

- 1793 CSV records: 1074 labeled by `meta_2014.json` (no brand/model ids) + 719 by `meta_2017.json`
  (detailed brand/model ids), 11 appliance types, 30 kHz, 2 columns (current, voltage), no header.
- Use `ml/preprocess/plaid.py` — it merges both metadata files, centres an 8192-sample window on the
  smoothed |dI/dt| switch-on edge, and holds out whole `(type, brand, model_number)` groups.
- The course script `preprocessing/PLAID/preprocess_plaid.py` reads only `meta_2017.json`, crops the
  first 3000 samples (the event is at ~17% of the record on median; only 2.9–6.3% of events fall in
  the first 3000 samples) and uses a random record split that leaks model groups. Do not cite its
  numbers; it can serve as a skeleton only.

## 3. Target mapping

### UK-DALE (primary, 5 appliances)

`fridge`, `kettle`, `microwave`, `dishwasher`, `washing_machine`

- 6 s sampling; 599-point window; stride 30.
- 70/15/15 time split; no random window split.
- Per-appliance z-score on train only.

### REDD (secondary, common appliances)

Use only appliances with enough labelled events in both train and test houses:

- fridge
- dishwasher
- microwave
- washing_machine
- kettle only if the channel exists and has enough events

REDD is 1 Hz; resample to 6 s for comparability with UK-DALE. Do not mix 1 Hz and 6 s windows in one training run.

### PLAID / WHITED

- Separate classification task, not Seq2Point.
- Features: V/I trajectory, RMS, peak, crest factor, FFT/spectral features where useful.
- Metrics: top-1/top-3 accuracy, macro-F1, confusion matrix.
- Do not report Event F1 for this branch; it is a different task.
- PLAID protocol: use `plaid_2017_grouped.npz` (719 records, 11 classes, 80 model groups; 487/96/136
  split, zero group overlap); PLAID-2014 (1074 records) is an optional secondary corpus built with
  `--include-2014` and must be labelled as a random-split corpus.

## 4. Training plan

### Stage 0 — audit before training

- Map REDD meter ids to appliance names; count ON events and missing periods per house.
- Drop appliances with too few events or long gaps; record the decision in the manifest.
- Verify `sum(individual channels) <= aggregate` and check time alignment.
- Write `manifest_redd.json` with source, license, md5, houses, appliances, split, window counts.

### Stage 1 — UK-DALE main evidence

- 5 appliances × 3 models (baseline / dilated / attention) × 3 seeds (7, 17, 42).
- 8 epochs fixed for comparability with the current results; optionally 15 epochs with early stopping as a secondary run.
- Main loss: MSE (current best evidence); Huber / weighted MSE as an ablation, not assumed better.
- Threshold selected on validation; report State F1 and Event F1 separately.
- Metrics: MAE, RMSE, SAE, State F1, Event F1, macro average, mean ± SD, 95% CI.
- Use block bootstrap for overlapping windows.

### Stage 2 — cross-house

- Train on House 1, zero-shot test House 2.
- Fine-tune only the last 1–2 layers on a small House-2 adaptation split; keep the test split untouched.
- Report zero-shot vs adapted; do not tune thresholds on the test house.

### Stage 3 — REDD + cross-dataset

- Train REDD houses 1–4, validation 5, test 6 (or leave-one-house-out if data allows).
- Train UK-DALE → test REDD; train REDD → test UK-DALE.
- Report the transfer drop separately from in-domain results.
- Use the common 4 appliances for cross-dataset tables; do not pretend the 5th exists if it is absent.

### Stage 4 — PLAID / WHITED classification

- Train a small 1D-CNN or feature-based classifier on PLAID/WHITED.
- Report top-1/top-3 and macro-F1; this supports the high-frequency preprocessing/transient branch.
- Keep it out of the Seq2Point MAE/Event-F1 table.

### Stage 5 — integration

- Choose the best model per appliance on validation only.
- Export ONNX; record model hash and dataset in the backend model manifest.
- Keep UK-DALE and REDD checkpoints in separate directories; never overwrite the demo model.
- Web/mobile only consume the backend; no client-side inference.

## 5. Minimal path if time is short

Priority order:

1. REDD loader + cross-dataset test (4 common appliances).
2. UK-DALE 3-seed mean ± SD.
3. UK-DALE House-1 → House-2 adaptation.
4. Event post-processing / threshold analysis.
5. PLAID/WHITED classification only if time remains.

This gives a defensible thesis contribution without claiming four-dataset training that was not completed.

## 6. Code gaps

- `scripts/download_datasets.py` currently supports only `ukdale` and `whited`; add `redd` and `plaid` or keep the download manual and record provenance.
- `ml/preprocess/ukdale.py` is UK-DALE-specific; add `ml/preprocess/redd.py` with channel mapping and 1 Hz → 6 s resampling. The course-repo `preprocessing/REDD/preprocess_redd.py` is a demo (hardcoded meter5, `stride=1`, ffill/bfill, no split/normalisation) and must not be used for thesis numbers.
- `ml/preprocess/plaid.py` now exists (event-centred + model-group holdout); next is the PLAID classifier training script.
- `ml/train/train_all.py` reads one `dataset_manifest.json` and writes to one checkpoint directory; add a `--dataset` / run-name prefix so REDD does not overwrite UK-DALE.
- The backend currently serves the UK-DALE ONNX set; multi-dataset serving needs a model registry, not a hard-coded checkpoint glob.
- PLAID/WHITED must not be forced into the 599-point Seq2Point loader.
