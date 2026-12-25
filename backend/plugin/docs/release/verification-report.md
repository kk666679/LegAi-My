# Release Verification Report

**Generated:** 2026-11-29T16:58:08+08:00
**Commit:** 95510308dc4da2f343171ea196191138165eb8a1
**Environment:** Windows 11, Python 3.14 (.venv), Docker unavailable, live Prisma Postgres reachable read-only, local Ollama/TGI unreachable.

## Executed checks

| Check | Command | Result | Evidence |
|---|---|---|---|
| Compile | `python -m compileall -q app` | PASS | `evidence/compileall-2026-11-29.log` |
| Ruff | `python -m ruff check app tests scripts` | PASS | `evidence/ruff-2026-11-29.log` |
| Pyright (touched scope) | `python -m pyright <touched files>` | PASS (0 errors) | `evidence/pyright-2026-11-29.log` |
| MCP tests | `pytest app/mcp/tests -q` | PASS (9 passed) | `evidence/pytest-mcp-2026-11-29.log` |
| Full pytest | `pytest -q` | FAIL/FLAKY (60 passed, 1 failed, 2 warnings) | `evidence/pytest-full-2026-11-29.log` |
| Release scripts lint/type | `ruff`/`pyright scripts/backfill_embeddings.py scripts/pgai_vectorizer_safe_setup.py` | PASS | `evidence/ruff-release-scripts-2026-11-29.log`, `evidence/pyright-release-scripts-2026-11-29.log` |
| Provider probes | scripted httpx/DB probes | BLOCKED | `evidence/provider-probe-2026-11-29.json` |
| pgai read-only | `python scripts/run_pgai_e2e.py` | BLOCKED (Windows asyncpg ProactorEventLoop incompat in script runtime) | `evidence/pgai-readonly-2026-11-29.log` |
| Retrieval eval | `python scripts/eval_retrieval.py` | PARTIAL (197-query lexical, existing report) | `docs/eval/retrieval_eval_report.json` |
| Docker compose config | `docker compose config` | BLOCKED (docker missing) | `evidence/docker-compose-config-2026-11-29.log` |

## Runtime gate status

- P0 Inference/embeddings: **BLOCKED/NOT VERIFIED**. Local TGI/Ollama unreachable; Ollama cloud tags 200 but embed/chat probes 401/404 on tested endpoints/models.
- P0 RLS cross-tenant: **BLOCKED/NOT VERIFIED**. SQL smoke script and CI wiring present; no disposable DB execution in this environment.
- P0 pgai/DiskANN: **BLOCKED/NOT VERIFIED**. Managed DB missing `ai`/`vectorscale`; no vectorizers; legal_chunk.embedding conflict prevents in-place vectorizer on existing table; embeddings 0.
- P0 500-case eval + citation validity: **BLOCKED/NOT VERIFIED**. 197-query lexical metrics only; no citation-validity production gate; dense/hybrid live path unproven.
- P1 Domain agent runtime quality: **BLOCKED/NOT VERIFIED**. Static wiring/imports and MCP tests pass; no live per-domain LLM/retrieval/citation eval.
- P1 Deployment E2E: **BLOCKED/NOT VERIFIED**. Docker unavailable.

## Known failures/flakiness

- `tests/integration/test_live_db_smoke.py`::test_live_legal_platform_smoke fails intermittently in full suite with asyncpg/event-loop teardown; passes alone previously. Not used as production pass evidence.

## Data-safety confirmation

No destructive DB operations executed during remediation. No Prisma public schema changes. No drop/overwrite of existing legal_chunk.embedding.
