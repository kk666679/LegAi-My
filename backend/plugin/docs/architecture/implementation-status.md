# Implementation Status - Legai-My Legal Agents Platform

**Schema policy:** Application code, Alembic migrations, RLS, and retrieval use the additive `legal_platform` schema. The `public` schema is Prisma-owned and is never modified by this application.

**Last updated:** 2026-11-29  
**Source of truth:** current repository code, `ruff`, `pyright`, `pytest`, and read-only live PostgreSQL checks.

## Implemented and locally verified

- **Project baseline**: `pyproject.toml` (Python `>=3.14,<3.15`), `requirements.txt`, `.env.example`, `.env.local` support, `.gitignore`, `.dockerignore`, Dockerfiles, `compose.yaml`.
- **Core runtime**: FastAPI app (`app/main.py`) with `/health`, `/health/providers`, `/health/tokenizers`, `/metrics`, auth, matters, documents, search, RAG query, agent run enqueue/status, approvals, audit.
- **Config/logging/security**: Pydantic settings with env aliases (TGI/Ollama/tokenizer), structlog JSON logging, Prometheus counters/histograms, JWT + bcrypt helpers, RBAC dependencies.
- **PostgreSQL coexistence**: additive `legal_platform` schema; Alembic head `0005_approvals_rbac`; live Prisma `public` schema untouched (`_prisma_migrations=1`).
- **Data model**: SQLAlchemy models for clients, matters, document records, agent runs/steps, audit events, RBAC, legal documents/chunks/citation edges, acts, human approvals.
- **Audit**: append-only audit event model with hash chaining helper and DB trigger in additive migrations.
- **MCP v2**: `app/mcp/` layout with config, exceptions, lifecycle, registry, middleware, schemas, services, tools, tests; FastMCP server mounted at `/mcp`; in-process registry with auth/authz/tenant/audit/rate-limit hooks; backward-compatible KB/Acts tool imports.
- **Agent runtime**: `AgentRunner`, `ToolRegistry`, skill/agent config loading, DB-backed agent dispatch, citation gate integration, Celery task execution.
- **Citation verification**: `CitationGate` fail-closed DB-first verification; LLM verification only when TGI configured.
- **RAG**: document ingestion/extraction/chunking/status/delete, lexical + hybrid RRF fallback retrieval, RAG query endpoint with grounded draft answers, context budgeting, citations, fail-closed citation gate.
- **Embeddings/tokenizers**: Ollama HTTP embedding provider with API-key auth and `/api/embed` fallback; tokenizer support via transformers/tokenizers/safetensors/sentencepiece with config aliases and health endpoint.
- **Workers**: Celery app/task configuration, agent run task, task status helper.
- **Evaluation**: retrieval eval script/report; KB/RAG/MCP unit tests.

## External infrastructure dependencies / blocked

- **Live TGI/Ollama model serving**: local `localhost:8081/8082` and `localhost:11434` are not reachable in this environment; provided Ollama cloud key is not usable for inference/embeddings.
- **Dense embeddings/pgai vectorizer**: live `ai`/`vectorscale` extensions are not available on the managed Prisma DB; pgai vectorizer creation remains blocked by destination/view strategy and embedding-column conflict.
- **Live RLS cross-tenant DB smoke**: not executed in this sandbox; live DB smoke test passes alone but is intermittent in the full suite.
- **Docker/compose E2E**: Docker is unavailable; compose updated but not validated.
- **OCR**: optional `pytesseract`/`pdf2image` runtime not verified.
- **500-case Phase 0 evaluation gate**: not met.

## Current verification

- `.\.venv\Scripts\python.exe -m ruff check app tests scripts` — **PASS**
- `.\.venv\Scripts\python.exe -m pyright` — **0 errors**
- `.\.venv\Scripts\python.exe -m pytest -q` — **60 passed, 1 failed, 2 warnings**
  - Failure: `tests/integration/test_live_db_smoke.py::test_live_legal_platform_smoke` (passes alone; full-suite event-loop flakiness).
  - Warnings: FastAPI `ORJSONResponse` deprecation in health/RAG API tests.
- `python -m pytest app/mcp/tests -v` — **9 passed**
- Live DB read-only check: PostgreSQL 17.2, extensions `pg_trgm`, `pgcrypto`, `plpgsql`, `prisma_postgres`, `vector`; `legal_platform` has 17 tables; `legal_document=37`, `legal_chunk=85`, embeddings `0`; Alembic head `0005_approvals_rbac`; public `_prisma_migrations=1`.

## Known limitations

- Dev auth fallback allows anonymous local user only in development; production must enforce JWT + RBAC + matter authorization.
- Many domain agent skills have no corresponding `app/agents/<name>/` implementation folders.
- Citation verification is DB-first/fail-closed but not a full semantic legal-authority verifier.
- pgai vectorizer destination RLS and DiskANN index are not runtime-verified.
- Compose has no PgBouncer service; TGI services are placeholders configured via `.env.local`.
