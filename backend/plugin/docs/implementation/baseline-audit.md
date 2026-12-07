# Phase 0 Baseline Audit Report

**Date:** 2026-11-27
**Repository:** nemotron-3-super
**Commit:** 8dd049d (feat: establish project architecture and Git LFS configuration)
**Assessment Type:** Static analysis + environment checks (no Docker/DB runtime)

> **Note:** This is a historical baseline audit from 2026-11-27. For current implementation status, see `docs/architecture/implementation-status.md`. Key updates since this audit: `ruff check app tests scripts` PASS; `pyright` 0 errors; `pytest -q` 60 passed, 1 failed (flaky live integration test), 2 warnings; ingestion/chunking/status/delete implemented; lexical retrieval + hybrid fallback path implemented; citation-gated draft RAG responses implemented; provider/tokenizer probing implemented; MCP v2 registry/middleware/services/tools implemented; compose updated to use `.env.local` and Python 3.14 Dockerfiles. Live managed DB currently has `legal_document=37`, `legal_chunk=85`, embeddings `0`.

---

## 1. Environment & Tooling

| Component | Status | Notes |
|-----------|--------|-------|
| Git | ✅ Clean | `main...origin/main`, only untracked `.kilocodemodes` |
| Python | ⚠️ System 3.14 only | `.venv` exists but unpopulated (no fastapi, sqlalchemy, pytest, ruff, pyright) |
| Docker | ❌ Not available | Cannot run compose, DB, or integration tests |
| pytest | ❌ Not installed | Unit/integration tests cannot execute |
| ruff/pyright | ❌ Not installed | Lint/type checking unavailable |
| Static analysis | ✅ Passed | `ast.parse` on 106 project `.py` files: 0 errors after BOM fix |

**BOM Fix Applied:** Stripped UTF-8 BOM from 3 files:
- `app/mcp/pg_tools.py`
- `tests/unit/test_pg_tools.py`
- `scripts/validate_pg_foundation.py`

---

## 2. Architecture Assessment

### 2.1 Target Architecture (from docs)
- **FastAPI + Celery + Redis** application layer
- **PostgreSQL 17 + pgai/pgvector/pgvectorscale** as single authoritative store
- **FastMCP 4** for tool exposure
- **TGI/vLLM/MLX** for model serving (Super + Bolt)
- **Qdrant removed** - PostgreSQL-only retrieval

### 2.2 Current Implementation State

| Layer | Status | Gaps |
|-------|--------|------|
| Config/Logging/Metrics | ✅ Scaffolded | Prod hardening incomplete |
| Database Models | ⚠️ Partial | Dual migration tracks (Alembic vs Phase 1 SQL) |
| Migrations | ⚠️ Split | Alembic: core tables; Phase 1 SQL: pgai tables + RLS |
| RLS | ⚠️ Designed, not verified | pgai destination tables unprotected |
| Ingestion | ⚠️ Basic | No chunking, no extraction pipeline, no embedding trigger |
| Retrieval | ⚠️ Partial | Hybrid RRF implemented but needs live pgai/embeddings |
| Agent Runtime | ⚠️ Mock-heavy | Most agents return static/hardcoded outputs |
| MCP Tools | ⚠️ Disconnected | FastMCP tools not wired to agent runtime |
| Citation Verification | ⚠️ Isolated | Not integrated as mandatory pipeline gate |
| Auth/RBAC | ❌ Minimal | Dev fallback allows anonymous; no org/matter model |
| Audit | ⚠️ Model only | No DB-enforced immutability |
| API Surface | ⚠️ Minimal | Only matter/doc/agent-run endpoints |
| Deployment | ⚠️ Compose only | No PgBouncer, no model services, no CI |

---

## 3. Critical Findings (Release Blockers)

### P0 - Dual Schema/Migration Tracks
- **Alembic** (0001, 0002): `clients`, `matters`, `document_records`, `agent_runs`, `agent_steps`, `audit_events`, `acts`, `acts_embeddings`
- **Phase 1 SQL** (`db/migrations/001_phase1_foundation.sql`): `legal_document`, `legal_chunk`, `citation_edge`, extensions, roles, RLS
- **Impact:** Fresh deploy path ambiguous; runtime will fail depending on which migrations ran
- **Files:** `alembic/versions/0001_core_platform.py`, `0002_acts.py`, `db/migrations/001_phase1_foundation.sql`

### P0 - RLS Not Runtime-Verified
- Phase 1 SQL enables `ENABLE/FORCE ROW LEVEL SECURITY` on `legal_document`/`legal_chunk`
- `db/tests/rls_smoke.sql` exists but not executed
- pgai vectorizer destination tables/views have no RLS policies
- **Impact:** Potential cross-matter data leakage
- **Files:** `db/migrations/001_phase1_foundation.sql`, `db/tests/rls_smoke.sql`

### P0 - Agent Runtime Mostly Mock
- `LegalRetrieveAgent.run()`: "Simulate case retrieval" (line 28)
- `LegalAnalyseAgent.run()`: "Mock analysis" (line 28)
- `LegalConveyancingAgent.run()`: "Mock LLM response" (lines 30, 54)
- `LegalAuditAgent.run()`: "In production, store in database" (lines 31, 35)
- Only `CitationVerifier` uses real LLM+tool loop
- **Impact:** No credible legal reasoning capability
- **Files:** `app/agents/legal_retrieve/agent.py`, `legal_analyse/agent.py`, `legal_conveyancing/agent.py`, `legal_audit/agent.py`

### P0 - MCP Tools Disconnected from Agent Runtime
- `AgentService.execute_run` registers only `register_legal_db_tools` (5 read tools)
- FastMCP exposes KB/Acts/pg tools separately at `/mcp` mount
- Agent allowed action lists include tools with no implementations
- **Impact:** Agents cannot execute declared workflows
- **Files:** `app/services/agents.py:72-80`, `app/mcp/legal_db_server.py`, `app/mcp/pg_tools.py`, `app/mcp/kb_tools.py`

### P0 - No Ingestion→Chunking→Embedding Pipeline
- `DocumentService.ingest()` writes raw file + inserts `legal_document` body only
- No `legal_chunk` creation, no extraction/OCR, no chunking strategy
- pgai vectorizer commented as "Phase 2 manual"
- **Impact:** Retrieval has no searchable chunk corpus
- **Files:** `app/services/documents.py`, `db/migrations/001_phase1_foundation.sql` (vectorizer comment)

### P1 - Embedding/Query Consistency Unverified
- Retrieval assumes `legal_chunk.embedding` + `ai.ollama_embed` + bge-m3 1024-dim
- `acts_embeddings.embedding` is `Text` in Alembic (should be `vector(1024)`)
- No single embedding service abstraction
- **Impact:** Silent degradation or dimension drift
- **Files:** `app/services/retrieval.py`, `app/mcp/pg_tools.py`, `alembic/versions/0002_acts.py:36-44`

### P1 - Citation Verification Not Fail-Closed Pipeline Gate
- `CitationVerifier` exists but not mandatory in agent flow
- `compare_holding_to_claim` uses naive token overlap
- No structured claim-citation schema at API boundary
- **Impact:** Hallucinated/unsupported claims can pass as drafts
- **Files:** `app/agents/citation_verifier.py`, `app/mcp/legal_db_server.py`

### P1 - Authz/RBAC Incomplete
- Dev fallback returns anonymous user when no bearer token
- No organization/matter membership models
- No object-level authorization in endpoints/services
- **Impact:** Unauthorized access risk in non-dev environments
- **Files:** `app/core/security.py:45-54`, `app/main.py`

### P1 - Audit Not DB-Immutable
- `AuditEvent` model comment says "append-only in prod"
- Migration creates table/indexes only, no REVOKE/trigger/policy
- Hash chain uses global latest event (not transactional)
- **Impact:** Audit tampering and hash-chain race possible
- **Files:** `app/models/audit.py`, `app/services/audit.py`, `alembic/versions/0001_core_platform.py`

---

## 4. Code Quality Signals

| Check | Result |
|-------|--------|
| AST parse (106 files) | ✅ 0 errors (after BOM fix) |
| `python -m compileall app` | ✅ Passes |
| Mock/static markers found | 6 agents with explicit mock comments |
| TODO/FIXME markers | Few (mostly in audit model comment) |
| Untracked files | `.kilocodemodes` only |

---

## 5. Test Baseline

| Test Suite | Status | Notes |
|------------|--------|-------|
| Unit tests | ❌ Cannot run | pytest not installed in environment |
| Integration tests | ❌ Cannot run | No Docker/DB |
| Lint (ruff) | ❌ Cannot run | Not installed |
| Type check (pyright) | ❌ Cannot run | Not installed |

*Per `docs/architecture/implementation-status.md`: 11 unit tests passed in previous session (config, action_space, citation_verifier, kb_service, kb_tools, pg_tools)*

---

## 6. Documentation Alignment

| Doc | Status | Notes |
|-----|--------|-------|
| `README.md` | ⚠️ Model card + consolidation notes | Not a product roadmap |
| `docs/architecture/implementation-status.md` | ✅ Current | Most accurate status source |
| `docs/architecture/phase-0-decisions.md` | ✅ Gates defined | G0-1 through G0-6 not executed |
| `docs/runbooks/migration-checklist.md` | ✅ Gates listed | All unchecked |
| `docs/runbooks/phase1-verification.md` | ✅ Runbook ready | Not executed |

---

## 7. Immediate Blockers for Progress

1. **No Docker/PostgreSQL** - Cannot verify RLS, run migrations, test pgai vectorizer
2. **No pytest/ruff** - Cannot validate code changes or run test suite
3. **Unpopulated venv** - Dependencies not installable in this session (network?)
4. **Dual migration tracks** - Must reconcile before any DB work

---

## 8. Recommended Next Steps (Priority Order)

1. **Reconcile migrations** → Single authoritative Alembic path including pgai tables + RLS + pgai destination governance
2. **Add RBAC models** → organizations, users, organization_members, matter_members
3. **Implement ingestion pipeline** → extraction, chunking, legal_chunk persistence, vectorizer trigger
4. **Build AgentRunner framework** → Shared LLM/tool execution replacing mock agents
5. **Centralize tool registry** → Schemas, allow-lists, session-bound implementations
6. **Integrate citation gate** → Mandatory fail-closed verification in agent pipeline
5. **Add audit immutability trigger** → DB-enforced append-only
6. **Create evaluation harness** → Versioned dataset, retrieval + citation metrics
7. **Environment setup** → Docker, populated venv, CI pipeline

---

*This audit is based on static repository inspection and local command checks. Docker/DB/runtime integration and full pytest suite were not executed due to environment constraints.*