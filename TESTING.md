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
