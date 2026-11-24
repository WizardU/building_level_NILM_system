# feat/backend-mobile — USP backend + mobile H5

**Owner:** U SENGPAN (USP)  
**Base:** `main` (`86bd6db`)  
**Branch:** `feat/backend-mobile`  
**Tag:** `v0.1-backend-mobile`  
**Scope:** FastAPI backend + Uni-app H5 mobile client + OpenAPI contract.

## What this branch adds

| Path | Contents |
|---|---|
| `backend/` | FastAPI app, 9 routers, SQLite, JWT, replay, analytics |
| `mobile/` | Uni-app H5 client (5 pages, 4 tabs, English UI) |
| `openapi/` | `NILM.json`, 38 paths |
| `scripts/` | `smoke_api.py`, `export_openapi.py`, `demo_mobile.*` |
| `HANDOFF/` | evidence, ownership, runbook, 8-epoch audit, report corrections |

## What this branch does **not** include

- `web/` — Jin Xinyi's M4 branch (`feat/web-frontend`)
- `preprocessing/` — Jin Xinyi's M1 branch (`feat/data-preprocessing`)
- `ml/` — model training/checkpoints; ONNX files are large and owned by the M2 track.
  The backend intentionally falls back to `heuristic` when models are absent; `/readyz` reports the truth.
- `data/` — raw/processed datasets are gitignored.
- `report_build/` — local evidence only, not course code.

## Branch format

Matches the group convention:

```text
feat/data-preprocessing
feat/web-frontend
feat/backend-mobile
```

## Commit / tag

```powershell
git checkout -b feat/backend-mobile origin/main
git add backend mobile openapi scripts HANDOFF
git commit -m "feat(usp): add backend API and Uni-app H5 client"
git tag v0.1-backend-mobile
git push -u origin feat/backend-mobile
git push origin v0.1-backend-mobile
```

## Run

See `backend/README.md` and `mobile/README.md`.
The OpenAPI contract is `openapi/NILM.json`; the 21-check smoke test is
`scripts/smoke_api.py`.
