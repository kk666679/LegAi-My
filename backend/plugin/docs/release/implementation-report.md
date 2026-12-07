# Implementation Report

**Generated:** 2026-11-29T16:58:08+08:00
**Commit:** 95510308dc4da2f343171ea196191138165eb8a1
**Scope:** Release-remediation implementation changes (code/schema/config/CI/docs/tests). Runtime infra gates remain blocked.

## Implemented in working tree

### Security / tenant isolation
- API matter-scoped RBAC dependencies enforced for document, approval, audit, agent-run, search, RAG routes (`app/main.py`, `app/core/rbac.py`).
- Matter creation assigns owner MatterMember (`app/services/matters.py`).
- AgentService.create_run defense-in-depth matter write check (`app/services/agents.py`).
- MCP authentication validates JWT via app security; dev fallback preserved (`app/mcp/middleware/authentication.py`).
- MCP authorization adds DB-backed `authorize_matter`; registry enforces matter auth/pre-exec `app.matter_id` binding for matter-sensitive tools (`app/mcp/middleware/authorization.py`, `app/mcp/registry.py`).
- MCP tool annotations: 
esearch.search, pg.hybrid_search/citation_trace/statute_currency, kb.ingest, `agents.dispatch` require matter/write constraints.
- `agents.dispatch` queues through real AgentService.create_run when authenticated matter session exists.

### Agent framework
- 02_domains coverage: 20 generated DomainSkillAgent packages + conveyancing alias; canonical 21 domain IDs in `app/agents/domain_registry.py`.
- Registry/config/dispatch resolve canonical IDs and aliases (`app/agents/registry.py`, `app/services/agents.py`, `app/agents/skill_loader.py`).
- SkillRegistry loads 33 skills.

### Embeddings / pgai lifecycle controls
- Embedding readiness probe before chunk backfill; structured failure on unavailable provider/dimension mismatch (`app/services/embeddings.py`).
- pgai E2E script supports read-only, mutating isolated scratch schema, stale cleanup, safety refusals (scripts/run_pgai_e2e.py).
- Existing legal_platform.legal_chunk.embedding is preserved; no drop/overwrite migration applied.

### Deployment / CI
- compose.yaml: pgbouncer, Redis healthcheck, API healthcheck, APP_ENV, health-conditioned dependencies, vectorizer-worker depends on db+ollama.
- .github/workflows/ci.yml: lint/typecheck, migrations, RLS smoke, Ollama readiness/pull bge-m3, stale pgai cleanup, mutating pgai E2E, pytest+coverage, Docker build.

### Verification/test stability
- `tests/integration/test_live_db_smoke.py` no longer disposes global cached engine.
- MCP tests: 9 passed in this env.


### Release-remediation scripts (additive, safe)
- `scripts/backfill_embeddings.py`: idempotent checkpointed backfill; selects only `embedding IS NULL`; updates only `WHERE embedding IS NULL`; provider readiness probe; dry-run; machine-readable JSON report/checkpoint. **No overwrite of existing embeddings.**
- `scripts/pgai_vectorizer_safe_setup.py`: read-only inspection + optional additive sidecar destination creation; refuses in-place vectorizer on existing `legal_chunk.embedding` table to avoid `column "embedding" specified more than once`; records safe policy.
## Not implemented as runtime-proven

- Live TGI/Ollama inference and embedding generation.
- Dense embedding backfill on live corpus.
- pgai vectorizer/DiskANN on production-capable DB.
- Live two-tenant RLS DB isolation.
- 500-case Phase 0 citation-validity gate pass.
- Per-domain agent runtime quality/eval.
- Full compose E2E.

## Data-safety statement

No destructive DB operations performed. No Prisma public schema alterations. No legal_chunk.embedding drop/rename/overwrite. Existing live data preserved.
