# Backend API — course repo branch

This directory is the FastAPI backend for the NILM system.

## Run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Health check:

```text
GET http://127.0.0.1:8000/readyz
```

If `ml/checkpoints/*.onnx` is not present in this branch, `/readyz` reports
`backend=heuristic`; this is intentional. The ONNX artifacts are model-delivery
files and are not stored in the course code repo. Obtain them from the M2
algorithm branch/artifact package and place them in `ml/checkpoints/`.

## API

- OpenAPI contract: `../openapi/NILM.json` (38 paths)
- 21 API checks: `../scripts/smoke_api.py`
- Auth: `admin / admin123` in the seeded demo database

## Branch

`feat/backend-mobile` (owner: U SENGPAN / USP), based on `main`.
