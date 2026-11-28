# Environment — this machine (2026-11-26)

Everything below was installed and verified **on this computer**; no step is
copied from the old machine. `NILM/scripts/check_env.py` re-prints this report
and exits non-zero when something is missing.

## 1. Hardware and OS

| Item | Value |
|---|---|
| GPU | NVIDIA GeForce RTX 5070, 12.8 GB, compute capability **sm_120** (Blackwell) |
| Driver | 621.01, CUDA UMD 13.5 |
| OS | Windows 11 (10.0.26200) |
| Disk | D: has ~105 GB free (package + datasets live there) |

## 2. What was installed

| Component | Location | Version / state |
|---|---|---|
| Backend venv | `NILM/backend/.venv` | Python 3.12.14, FastAPI 0.165, SQLAlchemy 2.1.9, ONNX Runtime 1.32, python-jose 3.5, pytest 9.2 |
| ML venv | `NILM/ml/.venv` | Python 3.12.14, **torch 2.9.0+cu128**, numpy 2.5.5, pandas 3.1.1, h5py 3.16, onnxruntime 1.32, scikit-learn 1.9.1, scipy 1.18.1, matplotlib 3.11.2, PyTables 3.11.1, soundfile 0.14, seaborn 0.13.2 |
| Node toolchain | `NILM/.tools/node-v22.14.0` | Node **v22.14.0**, npm 10.9.2 (matches the README's `.tools/node-v22.14.0` convention) |
| Web deps | `NILM/web/node_modules` | 85 packages, `npm run build` → ✓ 7.7 s |
| Mobile deps | `NILM/mobile/node_modules` | 960 packages, `npm run build:h5` → ✓ Build complete |
| WHITED raw data | `preprocessing/WHITED/DATEN` | 1339 FLAC files, 322 MB |
| UK-DALE raw data | `NILM/data/raw/ukdale.h5.zip` | 5.47 GB (see §5) |

The two venvs are created from the bundled Python 3.12 runtime
(`C:\Users\pc\.dsh\dsh-runtimes\...\python.exe`) because the system Python is
3.14 and several wheels (torch, PyTables) do not exist for it yet.

`pip` and `npm` caches and temp directories are redirected into
`NILM/.tmp` and `NILM/.piptmp` so the package stays self-contained.

## 3. GPU training is verified, not assumed

`uvm`/`nvidia-smi` sees the card; PyTorch sees it too:

```
torch 2.9.0+cu128 | CUDA 12.8 | arch list includes sm_120
```

A smoke run of this project's own models (`models/seq2point.py`, batch 256,
599-sample windows) on `cuda:0`:

| Model | Params | ms/step | windows/s | peak VRAM |
|---|---:|---:|---:|---:|
| baseline | 30.70 M | 16.2 | 15,790 | 0.73 GB |
| dilated | 9.84 M | 6.9 | 36,906 | 0.51 GB |
| attention | 9.84 M | 7.8 | 32,745 | 0.43 GB |

At 32.7 k windows/s one epoch over the 60,797 training windows takes ~2 s of
compute, so the **P1-1 3-seed plan is now hours of wall-clock at most, not
days**. bf16 is supported (`torch.cuda.is_bf16_supported() == True`).

### 3.1 One real epoch on the shipped windows (end-to-end, GPU)

`NILM/.tmp/train_smoke.py` loads `ukdale_house1_fridge_train.h5`, trains the
attention model for one epoch on `cuda:0` and evaluates on val:

```
epoch 1: 237 steps in 17.4 s (3,481 windows/s) train MSE 1.5021
val after 1 epoch: MAE 26.757 W  event F1 0.832 (P 0.831 / R 0.834)
peak VRAM 0.49 GB
```

So the honest planning number is **~17 s per epoch per appliance** (data
movement included, single process). The P1-1 grid — 5 appliances × 2 models ×
seeds 7/17/42 × 8 epochs ≈ 120 epochs — is roughly **35–60 minutes per model
family**, which fits in one evening rather than the "two nights" the plan
assumed. That is the biggest change this machine brings to the schedule.

### 3.2 Training → ONNX → serving round-trip

`NILM/.tmp/roundtrip_onnx.py` trains a few real batches, saves a throwaway
checkpoint, exports it with the project's `ml/export/export_onnx.py`, and loads
it back through `InferenceEngine`:

```
trained 16 batches on cuda:0, final batch MSE 1.2426
exported fridge_attention.onnx (39.4 MB)  (parity OK)
engine loaded appliances: ['fridge'], version bb4c2b40022f
parity: max |torch - onnx| = 0.000034 W over 512 windows
test MAE: torch 40.649 W, onnx 40.649 W
```

So the export path still holds under torch 2.9 (the legacy exporter is used,
opset 17), and the served model is numerically the trained model.

## 4. Preprocessing pack (`preprocessing/`, the v2 scripts)

Status: **logic verified, one Windows bug fixed, WHITED run on real data,
UK-DALE waiting for its raw file.**

### 4.1 Windows UTF-8 fix (applied to all 8 scripts)

The scripts print emoji (`📦 …`). On a Chinese Windows console the encoding is
GBK, so the first print raises `UnicodeEncodeError` and the run dies before any
data is processed. Each script now starts with a small idempotent guard:

```python
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
```

Verified by running the UK-DALE script with **no** `PYTHONUTF8`/`PYTHONIOENCODING`
set — it now runs to completion.

### 4.2 Logic verification against a known-answer synthetic file

`NILM/.tmp/preflight_preprocess.py` builds a small NILMTK-format HDF5 (60,000
samples at 6 s, fridge square cycles, a deliberate 3.3 h outage, a slow power
ramp) and runs the real `preprocess_ukdale_v2.py` against it. All checks pass:

- nine arrays, `X (N, 599)`, `X/Y/S` lengths agree, all finite;
- **train-only z-score**: `train_mean` 341.6991 vs ground truth 341.6945,
  `train_std` 81.2507 vs 81.2520, and ≠ the global mean 385.6527 (no leakage);
- chronological `train < val < test` (341.5 < 464.0 < 511.5);
- `S == (Y >= threshold)` in all splits; targets stay in watts;
- the outage contributes missing rows instead of being interpolated through.

### 4.3 WHITED v2 on real data — device holdout verified

```
preprocess_whited_v2.py  (DATEN: 1339 FLAC files)
→ whited_dataset_v2.npz : 26 multi-device classes, train 700 / val 169 / test 170
→ devices: train 70 / val 17 / test 17, pairwise overlap = 0
→ label_mapping.json + web_high_freq_fingerprints.json
```

That is the **P2-4 device-holdout requirement met on data**, not a random
split: no physical device appears in two splits. Note the class count is *26
multi-device classes* (test covers 15 of them), which differs from the 40-class
/ 18-class figure quoted in the plan — the evidence file should be updated to
the v2 definition before those numbers are compared.

### 4.4 Validation results

All four v2 pipelines were exercised, with ground truth where the raw data is
not yet available:

| Script | How it was checked | Result |
|---|---|---|
| `preprocess_ukdale_v2.py` | synthetic NILMTK file with known ramp + outage (`NILM/.tmp/preflight_preprocess.py`), **then the real 5.9 GB HDF5** | ✅ synthetic: train-only stats exact (341.6991 vs 341.6945); **real: 5 appliances, ~900 k train windows each, stats reproduce exactly (380.848303 / 461.984903) and differ from the whole-series mean (390.12)** |
| `preprocess_redd_v2.py` | synthetic dual-leg file (`NILM/.tmp/preflight_redd.py`) | ✅ mains = 500.41 = both legs (single leg would be 300.58), std matches |
| `preprocess_whited_v2.py` | **real data**, 1339 FLACs | ✅ 26 classes, 700/169/170, device overlap 0 |
| `preprocess_plaid_v2.py` | synthetic PLAID CSVs with the switch-on at sample 7000 (`NILM/.tmp/preflight_plaid.py`) | ✅ crop centred at `PRE_TRIGGER`, 5 A step recovered, house overlap 0 |

### 4.4.1 What the real UK-DALE run produced

`ukdale.h5` (5.90 GB) covers **all five houses**; building 1 alone has 54 meters and
21,837,636 mains samples (4+ years at 6 s). Running the v2 script for building 1:

| Appliance | train windows | val | test | test ON ratio | threshold |
|---|---:|---:|---:|---:|---:|
| fridge | 911,741 | 5,397 | 5,347 | 40.6 % | 50 W |
| kettle | 875,268 | 5,007 | 5,153 | 0.66 % | 500 W |
| microwave | 924,918 | 5,413 | 5,319 | 0.26 % | 200 W |
| dishwasher | 946,501 | 5,627 | 5,612 | 3.30 % | 100 W |
| washing_machine | 918,479 | 5,495 | 5,521 | 1.85 % | 100 W |

Sanity: the fridge distribution matches the frozen 2014 windows (mean 40.6 vs
39.2 W, p99 246 vs 247 W), so the channel map is right — the 1850 W maximum is a
compressor/defrost spike that the shipped data has too.

**Two consequences worth planning around:**

1. The v2 script trains on the **whole house history**, not the 2014-01→07 window
   the frozen dataset used: ~900 k windows per appliance instead of 60,797 (15×).
   At the measured 3,481 windows/s that is **~4.3 min per epoch, ~35 min per
   appliance for 8 epochs** — one model×seed ≈ 3 h, and 2 models × 3 seeds ≈
   17 h. Still feasible, but no longer "an evening". Training on the frozen
   60 k-window dataset stays at ~17 s/epoch.
2. Cleaning is per appliance (6,318 segments for fridge), so each appliance's
   train split covers a slightly different row set — expected, but it means
   cross-appliance statistics are not computed over identical rows.

### 4.5 Second Windows bug fixed (empty split crash)

`preprocess_plaid_v2.py` and `preprocess_whited_v2.py` built their index arrays as
`np.array([i for i, g in enumerate(groups) if g in split])`. When a split ends up
**empty** — which happens on a small house/device pool — that is a float array
and `X[idx]` raises `IndexError: arrays used as indices must be of integer (or
boolean) type`. Both now pass `dtype=np.int64`, so a thin split produces an
empty split instead of a crash. This was found by the PLAID preflight, not by
inspection.

### 4.6 Residual risk worth recording

PLAID v2 splits by **house** (`meta.location`), not by `(type, brand, model)`.
That fixes the random-record leakage the plan flagged as G5, but the same
physical *model* can still appear in both train and test if two houses own it.
If the thesis wants a model-group holdout, the metadata gives brand/model per
record and the grouping key needs changing. WHITED v2 does hold out whole
devices (verified above), so it is the stronger of the two.

### 4.7 Commands

```powershell
cd preprocessing\UKDALE
..\..\NILM\ml\.venv\Scripts\python.exe preprocess_ukdale_v2.py   # fridge (default)
..\..\NILM\ml\.venv\Scripts\python.exe ..\..\NILM\.tmp\run_ukdale_all.py  # all 5

cd ..\REDD
..\..\NILM\ml\.venv\Scripts\python.exe preprocess_redd_v2.py

cd ..\WHITED
..\..\NILM\ml\.venv\Scripts\python.exe preprocess_whited_v2.py

cd ..\PLAID
..\..\NILM\ml\.venv\Scripts\python.exe preprocess_plaid_v2.py
```

## 5. Raw data

| Dataset | State |
|---|---|
| WHITED | ✅ 1339 FLACs (322 MB) via the HuggingFace mirror |
| UK-DALE | ✅ 5.47 GB zip + 5.90 GB h5 from CEDA (§5 note on the resume), 5 appliances preprocessed |
| REDD | ✅ **401.3 MB from Zenodo record 13917372**, MD5 `c29567f642a514cec76eba9bc302dfc5` — byte-identical to the official file the project documents. Linked into `preprocessing/REDD/redd.h5`; 6 buildings, b1 has 21 meters (incl. 1/2 mains, 5/6/11 appliances) |
| PLAID | ⏳ raw CSVs not in the workspace yet (user has them locally); the *processed* `plaid_2017_grouped.npz` is already in the package. Expected layout: `preprocessing/PLAID/data/2017/2017/*.csv` + `data/meta_2017.json` |

## 6. Verified end to end

| Check | Result |
|---|---|
| `setup/portable_check.py` | **48 passed, 0 failed** |
| `pytest tests` (backend venv) | 84 passed, 1 skipped (ONNX test needs the ML venv) |
| `pytest` ML files (ml venv) | 61 passed |
| `/readyz` | `backend=onnx`, 5 appliances, `models_ready=true` |
| `scripts/smoke_api.py` | **all 21 checks passed** |
| `npm run build` (web) | ✓ 7.7 s |
| `npm run build:h5` (mobile) | ✓ Build complete |
| `npm run dev` (web) + `/api` proxy | ✓ SPA served; `/api/v1/auth/me` → 401 proxied to the ONNX backend |
| Per-appliance manifest routing | ✓ `/readyz` reports `manifest=true`; fridge served by baseline, the other four by attention |
| v2 full-history import | ✓ `preprocess.import_v2` converts the v2 `.npz` into the project's window format + manifest; 1-epoch training on the imported fridge data runs end-to-end (see `V2_PIPELINE.md`) |
| GPU smoke (3 models) | ✓ finite losses, sm_120 kernels |

### Cold-start note

On a **brand-new** database the first `scripts/smoke_api.py` run reports
`appliance usage` as unavailable. That endpoint serves the latest *cached*
disaggregation window, and on a cold start the cache is empty until
`/disaggregation/result` has been called once. Run the smoke test a second time
(or call that endpoint first) and it is 21/21. The shipped `nilm.db` was seeded
on 2026-11-25, so its measurements ended a day before "now"; it was backed up to
`NILM/.tmp/nilm.db.package-backup` and re-seeded so the demo shows live data.

## 7. Working inside the DSH sandbox

Four operations need the wider permission mode because they spawn processes
with piped stdio or write outside the workspace:

| Operation | Why |
|---|---|
| `pip install` | pip unpacks into a temp dir with a user-only DACL the confined token cannot write |
| `npm install` | package postinstall scripts spawn with pipes (`spawn EPERM`) |
| `npm run build` / `dev` | esbuild starts a service process over pipes |
| anything writing `C:\Users\pc\...` | e.g. npm/matplotlib caches — redirect them into `NILM/.tmp` instead |

Matplotlib's font cache also lives outside the workspace; set
`MPLCONFIGDIR=NILM/.tmp/mpl` when running the plotting scripts.

## 8. Still open

1. Finish the UK-DALE download, extract `ukdale.h5`, and run the v2 pipeline on
   all five appliances (the runner is ready).
2. REDD (`redd.h5`) and PLAID raw CSVs are still missing; both have processed
   fallbacks in the package.
3. The GitHub repo is behind this workspace — nothing here has been pushed.

---

## 9. Reproducibility lock (2026-11-29)

Four hardening commits landed after the 2026-11-26 snapshot; they matter for the
3070 hand-off because the midterm evidence must not drift.

### 9.1 Exact versions

| File | Content |
|---|---|
| `ml/requirements.lock.txt` | exact pins of numpy/pandas/h5py/hdf5plugin/soundfile/**torch 2.9.0+cu128**/onnx/onnxruntime/scikit-learn/tqdm/pyyaml/matplotlib |
| `backend/requirements.lock.txt` | exact pins of fastapi/uvicorn/sqlalchemy/psycopg/pydantic/pydantic-settings/python-jose/passlib/bcrypt/onnxruntime/numpy/h5py/tqdm/httpx/pytest |

Install with `pip install -r requirements.lock.txt`. On a machine without CUDA
12.8, install torch from the matching index first and then the rest.

`scripts/record_env.py --label <machine>` writes
`docs/evidence/environment_<machine>.json` (python, platform, package versions,
CUDA/GPU). `environment_5070.json` is committed; **the 3070 must run the same
command and commit `environment_3070.json`** — the report's numbers come from
that machine, so its torch/CUDA versions are evidence.

### 9.2 Frozen midterm evidence

`scripts/manage_frozen.py --write` records SHA-256 of the eight JSON files the
report quotes (ablation, loss ablation, House 2, WHITED, PLAID, serving
manifest, both dataset manifests) into `ml/checkpoints/frozen_manifest.json`;
`--verify` fails if any of them changed. Re-runs must write
`*_retrained_<date>.json` instead of overwriting. `pytest tests/test_frozen_manifest.py`
enforces this in CI.

### 9.3 Fail-closed inference and calibration guards

| Guard | Behaviour |
|---|---|
| `ALLOW_HEURISTIC` (default **false**) | without a loadable ONNX model the service reports `backend=unavailable`, `/readyz` returns 503 and disaggregation returns 503 — it no longer fabricates appliance series |
| calibration guard | `calibrate_threshold` refuses splits with < 1 % positives and never returns a threshold below 0.5 x the appliance threshold (the REDD washing-machine collapse to 4 W) |
| evaluability gate | `evaluate_all` now returns `on_ratio` and `evaluable`; `seed_summary` excludes non-evaluable rows from the averages, like collapsed runs |

### 9.4 Test counts after the hardening

Full suites: **94 ML-side tests** and **48 backend tests** pass (133 unique, the
frozen-manifest test runs in both environments). The report cites these as
"133 automated tests".

```powershell
# ML environment
ml\.venv\Scripts\python.exe -m pytest tests/test_postprocess.py tests/test_metrics.py `
    tests/test_inference_engine.py tests/test_model_manifest.py tests/test_import_v2.py `
    tests/test_calibration_guard.py tests/test_frozen_manifest.py -q     # 83 passed
# Backend environment
backend\.venv\Scripts\python.exe -m pytest tests/test_backend_units.py `
    tests/test_api_contract.py tests/test_openapi_sync.py `
    tests/test_inference_fail_closed.py tests/test_frozen_manifest.py -q # 48 passed
```



---

## 10. Testing and CI (merged from TESTING.md, 2026-11-29)


# Tests

Regression suite for the NILM workspace (plan item **P3-1**). No ONNX weights
and no network are required: the API runs on its heuristic fallback and the
serving engine is pinned by a synthetic 3 KB ONNX model built inside the test.

## Run everything

```powershell
cd NILM
.\backend\.venv\Scripts\python.exe -m pytest tests -q
```

Expected: `88 passed, 4 skipped` — the skips are the ONNX tests
(`test_inference_engine.py`, `test_model_manifest.py`) and the v2 tests
(`test_import_v2.py`, `test_v2_eval_path.py`), which need the ML virtualenv.

The ML side runs in its own environment:

```powershell
cd NILM
.\ml\.venv\Scripts\python.exe -m pytest tests\test_postprocess.py tests\test_metrics.py `
    tests\test_inference_engine.py tests\test_model_manifest.py tests\test_import_v2.py `
    tests\test_v2_eval_path.py tests\test_compare_batches.py -q
```

Expected: `74 passed`.

> Under the Windows agent sandbox, add `-p no:cacheprovider` (pytest's cache
> writes land in a restricted temp directory).

## What is covered

| File | Covers |
|---|---|
| `test_postprocess.py` | Hysteresis latch, minimum ON/OFF dwell, gap fill, event matching (one-to-one, tolerance boundary), state/event scores, grid search with a recall floor, PR sweep, sampling-period retune. |
| `test_metrics.py` | MAE/RMSE/SAE (including the sparse-target cap), state and event F1 conventions, `evaluate_all` key contract. |
| `test_inference_engine.py` | ONNX serving contract: aggregate normalisation in, watts out, negative-power clipping, window-size and unknown-appliance errors, series padding/interpolation, model versioning, metadata filtering. |
| `test_model_manifest.py` | `model_manifest.json` routing: each appliance is served by the ONNX the manifest names (fridge baseline vs attention elsewhere), missing files are skipped, threshold comes from the manifest, and no manifest falls back to the legacy directory scan. |
| `test_import_v2.py` | v2 → project window importer: manifest written with the v2 aggregate statistics, target statistics taken from **train only** (val/test are deliberately shifted in the fixture), `y` normalised to mean 0 / SD 1, `--limit` respected, and a missing appliance exits non-zero. |
| `test_v2_eval_path.py` | The evaluation split must come from the manifest the checkpoint was trained with: `predict_split(..., manifest_path=...)` reads that dataset's HDF5 (7 vs 23 windows in the fixture) and denormalises with the checkpoint's statistics. Prevents "v2 model scored on the package test set". |
| `test_compare_batches.py` | Batch comparison maths: macro reduction is the mean of per-appliance reductions, multiple seeds are averaged, missing appliances are skipped, and the 8 %/6 % decision thresholds are the documented ones. |
| `test_backend_units.py` | Energy integration (`integrate_kwh`, `energy_kwh`, `coverage`), model-metrics service normalisation, MSE-over-Huber selection, empty-model behaviour. |
| `test_api_contract.py` | Order envelope, auth (401 paths), seeded inventory, realtime measurement, five appliances, disaggregation result shape + cache hit + invalid range, analytics endpoints, alerts, dataset card, `readyz` honesty, 404. |
| `test_openapi_sync.py` | `openapi/NILM.json` matches the live app: same paths, same methods, same title/version. |

## Deliberately not covered

- The 195 MB ONNX weights and the real disaggregation numbers: CI has neither.
  `scripts/smoke_api.py` (21 checks against a live server with the real models)
  remains the end-to-end gate on a machine that has them.
- Post-processing metrics on the real data: that is an evaluation run, not a
  unit test — see `ml/eval/postprocess_report.py` and
  `POSTPROCESS_EVIDENCE.md`.

## CI

`.github/workflows/ci.yml` runs three jobs on Python 3.12: ML units, API
contract, and a live-server smoke that boots uvicorn in heuristic mode and
checks `/health`, `/readyz` (503 without models) and the login flow.

The ML job installs `onnx`/`onnxruntime`, so it runs the post-processing,
metric, ONNX-serving, **manifest-routing** and **v2-importer** tests for real.
`test_v2_eval_path.py` needs `torch` and is therefore local-only (it skips
cleanly under CI).

---

## 2026-11-29 新增（加固测试）

| 测试 | 覆盖 | 环境 |
|---|---|---|
| `tests/test_frozen_manifest.py` | 冻结证据 SHA-256 未被覆盖（C4） | 任一环境 |
| `tests/test_calibration_guard.py` | 阈值校准门 + `evaluable` 门（A4） | ML 环境 |
| `tests/test_inference_fail_closed.py` | 无模型时服务 fail-closed、heuristic 需显式 opt-in（C5） | Backend 环境 |

当前基线：ML 环境 **83 passed**；Backend 环境 **48 passed**。

常用命令：

```powershell
# ML
ml\.venv\Scripts\python.exe -m pytest tests/test_postprocess.py tests/test_metrics.py `
    tests/test_inference_engine.py tests/test_model_manifest.py tests/test_import_v2.py `
    tests/test_calibration_guard.py tests/test_frozen_manifest.py -q
# Backend
backend\.venv\Scripts\python.exe -m pytest tests/test_backend_units.py tests/test_api_contract.py `
    tests/test_openapi_sync.py tests/test_inference_fail_closed.py tests/test_frozen_manifest.py -q
```

