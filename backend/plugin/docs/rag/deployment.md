# RAG Deployment Notes

## Local (Python)

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Required env (see `.env.example` / `.env.local`): `DATABASE_URL`, `DATABASE_URL_SYNC`, `REDIS_URL`, `TGI_SMALL_URL`, `TGI_LARGE_URL`, `OLLAMA_HOST`, `EMBEDDING_MODEL=bge-m3`.

## Docker

`compose.yaml` includes db/redis/ollama/vectorizer-worker/api/worker. Dockerfiles are `python:3.14-slim` (updated from 3.11 for parity with `pyproject.toml`).

## Migrations

Use Alembic with additive guardrails:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Do not run destructive operations against Prisma `public` tables.
