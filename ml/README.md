# ml — midterm training/eval package

This directory contains the midterm M2 code for U SENGPAN (USP).

- `models/` — Seq2Point baseline, dilated, attention
- `train/` — training loop, weighted losses, per-epoch history
- `eval/` — metrics, cross-house, bootstrap CI
- `inference/` — ONNX Runtime wrapper used by the backend
- `export/` — ONNX export helpers
- `preprocess/` — local UK-DALE fallback reader; **not** the official M1 pipeline
- `checkpoints/` — JSON/CSV evidence; binaries are gitignored

Current evidence is **8 epoch** (see `HANDOFF/EVIDENCE_AUDIT.md`). The report's
3-epoch text is stale and must be replaced.

No raw data (`data/`), `.pt`, `.onnx`, `.joblib`, or `whited_features.npz` are
committed.
