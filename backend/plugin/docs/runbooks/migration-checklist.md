# PostgreSQL + pgai Migration Checklist

**Status:** Approved plan, execution gated. Qdrant is removed from the target architecture and replaced by PostgreSQL + pgai/pgvector/pgvectorscale. Current live coexistence uses additive `legal_platform` schema via Alembic (head `0005_approvals_rbac`); `db/migrations/001_phase1_foundation.sql` is for fresh pgai-target databases.

## Gates

- [ ] G0-1 Embedding model locked (`bge-m3`, 1024-dim) and provider verified.
- [ ] G0-2 PG image/tag has `ai`, `vector`, `vectorscale`, `pg_trgm`.
- [ ] G0-3 RLS fail-closed test passes as non-owner, non-BYPASSRLS role.
- [ ] G0-4 Eval set: 500-item jurisdiction-balanced, 8 languages, annotated.
- [ ] G0-5 PgBouncer transaction mode + `SET LOCAL app.matter_id` validated.
- [ ] G0-6 Backup/PITR restore drill completed.

## Execution

1. [ ] For fresh pgai-target DBs, apply `db/migrations/001_phase1_foundation.sql`; for live Prisma coexistence, use Alembic `upgrade head` (additive `legal_platform` only).
2. [ ] Capture extension/table/policy/RLS evidence.
3. [ ] Run `db/tests/rls_smoke.sql`.
4. [ ] Pull/verify embedding model (`ollama pull bge-m3` or approved provider).
5. [ ] Create pgai vectorizer; inspect generated destination names/columns.
6. [ ] Apply/review RLS on pgai destination; re-test.
7. [ ] Backfill corpus into `legal_document`/`legal_chunk`.
8. [ ] Build DiskANN after backfill; capture settings/timings.
9. [ ] Implement MCP tools on PostgreSQL: `pg_hybrid_search`, `pg_citation_trace`, `pg_statute_currency`, `pg_vectorizer_status`.
10. [ ] **Unskippable:** run citation-validity/recall eval on PostgreSQL+pgai retrieval path.
11. [ ] Run shadow evaluation against legacy baseline only if legacy data exists; otherwise record N/A with rationale.
12. [ ] Production cutover only after gates pass and rollback window closes.

## Rollback

- Feature-flag retrieval/index config only within PostgreSQL/pgai variants (no Qdrant fallback).
- Revert to previous PostgreSQL schema/vectorizer version on citation-validity/recall regression.
- Preserve backups and PITR window through post-cutover audit.
