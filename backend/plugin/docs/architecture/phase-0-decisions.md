# Phase 0 — Architecture Decisions

**Status:** Approved for implementation (gate-controlled)  
**Date:** 2026-11-27  
**Scope:** Decisions required before Phase 1 schema execution, Phase 2 vectorizer activation, and Qdrant decommission.

This document is the Phase 0 decision record. Runtime verification is **not claimed** here; each gate requires execution evidence.

## Approval

The PostgreSQL + pgai consolidation plan is **approved for implementation**. Execution proceeds only through the phase gates below. No Qdrant decommission occurs before Phase 6 gates pass.

## Decision Register

| ID | Decision | Value | Status | Gate / Evidence |
|---|---|---|---|---|
| P0-D1 | Embedding model | `bge-m3` (Ollama/TEI), multilingual | **Approved (pending runtime verify)** | Verify 1024-dim output from selected provider before vectorizer creation. Record exact model tag/digest. |
| P0-D2 | Embedding dimensions | `1024` | **Approved** | Must match model output, `vector(1024)` columns, DiskANN index, and query embedding cast. |
| P0-D3 | PostgreSQL target | **PG17 on `timescale/timescaledb-ha:pg17`** | **Approved (proposed target)** | Resolves README/compose mismatch in favor of current compose image. Verify `ai`, `vector`, `vectorscale`, `pg_trgm` on selected image tag before Phase 1. Update README when verified. |
| P0-D4 | Runtime extensions | `ai` (CASCADE), `vector`, `vectorscale` (CASCADE), `pg_trgm` | **Approved** | `CREATE EXTENSION` output captured in Phase 1 evidence. |
| P0-D5 | Connection pooling | PgBouncer **transaction** mode for app/query traffic; direct DB connection for migrations and vectorizer worker | **Approved** | All RLS-scoped queries run inside explicit transaction and set `SET LOCAL app.matter_id = ...` / `set_config('app.matter_id', ..., true)`. No session-assumed matter state. |
| P0-D6 | Matter isolation | PostgreSQL RLS on `legal_document`, `legal_chunk`, and embedding store/view as required; `ENABLE` + `FORCE`; fail closed | **Approved** | CI/integration test: non-owner, non-`BYPASSRLS` role with no `app.matter_id` returns zero rows across all protected tables. |
| P0-D7 | Retrieval | Hybrid RRF: dense (`<=>` cosine on pgvector/vectorscale) + lexical (`tsvector`/`ts_rank`, `'simple'` config) | **Approved** | Not BM25. Dense arm carries cross-language recall; lexical arm same-language only. Jurisdiction/legal_system/in_force filters pushed down. |
| P0-D8 | Citation gate | Every legal claim cites `(source_id, paragraph/page)`. Separate citation-verifier confirms existence, on-point, and `in_force` before output. | **Approved** | Hard fail-closed. Unverified claims marked `draft_only`/flagged; no autonomous filing/write. |
| P0-D9 | Vectorizer lifecycle | Create after schema, model pull, and role/extension readiness. Let pgai manage destination table/view. | **Approved** | Do not pre-create embedding destination table. Verify generated store/view names and PK join columns after creation. |
| P0-D10 | Index lifecycle | Build DiskANN after backfill/load; explicit `indexing => ai.indexing_diskann(...)` on self-hosted. | **Approved** | Self-hosted default is `indexing_none()` in pgai; do not assume auto-index. Capture index build settings and timings. |
| P0-D11 | Qdrant replacement | **Qdrant removed; PostgreSQL + pgai/pgvector/pgvectorscale is the single retrieval store** | **Approved** | No Qdrant dependency in target runtime. Any legacy Qdrant data migration is out-of-scope unless separately approved; new implementation uses pgai only. |

## Gate Checks (must pass before Phase 1)

| Gate | Requirement | Owner | Evidence |
|---|---|---|---|
| G0-1 Embedding model | `bge-m3` returns 1024-dim vectors via selected provider/runtime | Tech Lead | Captured command/output; model tag/digest recorded |
| G0-2 Eval set | 500-item jurisdiction-balanced annotated eval set scoped to 8 languages | Legal Ops + ML | Dataset manifest, annotation guide, jurisdiction/language counts |
| G0-3 RLS harness | Integration test proves zero rows with unset `app.matter_id` under non-owner role | Senior DBA | Test run log in CI |
| G0-4 MCP skeleton | FastMCP + psycopg pool skeleton; transaction-scoped matter setting | Backend Lead | Smoke test, code review |
| G0-5 Model serving | TGI Super/Bolt or approved dev equivalents health-checked | DevOps | Endpoint health checks |
| G0-6 PG image/extensions | Selected image tag has `ai`, `vector`, `vectorscale`, `pg_trgm` | DBA/DevOps | `\dx`/extension query output |

## Runtime Composition (workspace scaffold)

Source: `compose.yaml`.

| Service | Image | Purpose | Notes |
|---|---|---|---|
| `db` | `timescale/timescaledb-ha:pg17` | PostgreSQL + pgai/vectorscale runtime target | Confirm extension availability on selected tag. Persistent volume. |
| `vectorizer-worker` | `timescale/pgai-vectorizer-worker:latest` | pgai vectorizer polling/processing | Direct DB URL; `OLLAMA_HOST=http://ollama:11434`; poll interval 5s. Pin image digest for production. |
| `ollama` | `ollama/ollama` | Local embedding/model runtime | Pull `bge-m3` before vectorizer activation. Expose/persist model cache for dev. |

## pgai 0.12.x API Corrections (normative)

These corrections override earlier draft pseudocode:

| Draft | Correct for pgai 0.12.x |
|---|---|
| `ai.embedding_openai(..., 'text-embedding-3-large', ...)` for bge-m3 | Use provider matching model. `bge-m3` is not OpenAI; use `ai.embedding_ollama(...)` or supported LiteLLM/provider path. Verify installed pgai supports chosen provider. |
| `scheduling => ai.scheduling_timescaledb(interval=>..., batch_size=>...)` | `schedule_interval` is the interval arg; no `batch_size`. Use `processing => ai.processing_default(batch_size=>..., concurrency=>...)`. |
| Pre-create `legal_chunk_embeddings` and join `e.legal_chunk_id=c.id` | Do **not** pre-create destination. pgai creates store/view. For source PK `id`, verify generated store join column (`id`/source PK) after creation. |
| `ai.embed('bge-m3', $1)` | Not verified in installed 0.12.x. Use verified provider embed function, or embed in application and pass `$1::vector(1024)`. |
| "BM25" over `tsvector` | `ts_rank` lexical search, not BM25. |
| DiskANN automatic on self-hosted | Self-hosted default indexing is `none`; set `indexing => ai.indexing_diskann(...)` explicitly and ensure worker/scheduler path is active. |

## RLS Invariants

- `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` on protected tables.
- Policy fails closed when `app.matter_id` is missing/empty/invalid.
- `SET LOCAL app.matter_id`/`set_config(..., true)` occurs inside the same transaction as protected queries.
- App role is non-owner, non-superuser, non-`BYPASSRLS`.
- Vectorizer worker role has only required privileges; evaluate RLS impact on worker reads/writes and use a dedicated role.
- RLS tests run as a dedicated verification role, never superuser/table owner.

## Phase 1 Minimum Schema

- `legal_document`: matter-scoped source document metadata, `in_force`, `privilege`, `search_tsv`, jurisdiction/language/legal_system.
- `legal_chunk`: pre-chunked content with inherited matter/jurisdiction/language/privilege, `search_tsv`, unique `(document_id, chunk_index)`.
- `citation_edge`: graph edges (`cites`, `distinguishes`, `overrules`, `amends`) with cycle-safe traversal support.
- Filter indexes: `(matter_id, jurisdiction, in_force, privilege)`, `(language)`, GIN `search_tsv`, GIN trigram on content.
- RLS policies for select/insert/update/delete as needed, fail-closed.

## Verification Gate (Phase 0/1 not runtime-executed)

Phase 0/1 is runtime-verified only after:

1. Extension presence on selected PG image/tag.
2. Table/index/policy creation.
3. RLS fail-closed under non-owner role with no `app.matter_id`.
4. RLS positive case under non-owner role with valid `app.matter_id`.
5. Vectorizer creation, queue pending/status, embedding generation, and DiskANN index build after Phase 2.
6. Retrieval eval (recall + citation-validity) before Qdrant decommission.

No runtime verification has been executed in this session.
