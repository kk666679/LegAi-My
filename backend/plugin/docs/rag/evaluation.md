# RAG Evaluation & Testing

## Executed in this environment

```powershell
.\.venv\Scripts\python.exe -m ruff check app tests scripts
.\.venv\Scripts\python.exe -m pyright
.\.venv\Scripts\python.exe -m pytest -q
```

Result: **51 passed, 1 failed, 2 warnings**, pyright 0 errors, ruff pass.
- Failure: live integration `tests/integration/test_live_db_smoke.py::test_live_legal_platform_smoke` (passes alone; full-suite flaky/intermittent).
- Warnings: FastAPI `ORJSONResponse` deprecation.

## Added tests

- `tests/unit/test_embeddings_service.py` - embedding cache/pgvector literal formatting.
- `tests/unit/test_rag_service.py` - RAG fallback when LLM unconfigured.
- `tests/unit/test_rag_api.py` - RAG endpoint and document status 404 behavior with mocked service.

## Not executed (blocked)

- Live PostgreSQL integration/RLS smoke: live managed DB is reachable for read-only smoke; `test_live_db_smoke.py` passes alone but is intermittent in the full suite.
- Live Ollama embeddings / pgai vectorizer: Ollama not running.
- Live LLM generation: TGI endpoints not configured/reachable.
- Docker compose end-to-end: Docker unavailable.

## Existing live-DB test

`tests/integration/test_live_db_smoke.py` is present and marked `integration`; it should be run only in an environment with configured live DB credentials and network access.
