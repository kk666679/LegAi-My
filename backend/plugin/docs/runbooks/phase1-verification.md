> **Coexistence note:** On the live Prisma-managed database, use the additive `legal_platform` schema and Alembic (`upgrade head`), not destructive application of `db/migrations/001_phase1_foundation.sql` to `public`. The commands below are for a fresh pgai-target database.

# Phase 1 Verification Runbook

**Status:** Not executed in this workspace session. Docker CLI unavailable here; run on a machine with Docker/psql.

## 1. Start stack

```powershell
docker compose up -d db ollama
docker compose ps
docker compose exec -T db pg_isready -U postgres -d postgres
```

## 2. Apply schema

```powershell
Get-Content .\db\migrations\001_phase1_foundation.sql | docker compose exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1
```

## 3. Verify extensions

```powershell
docker compose exec -T db psql -U postgres -d postgres -c "SELECT extname, extversion FROM pg_extension WHERE extname IN ('ai','vector','vectorscale','pg_trgm') ORDER BY extname;"
```

## 4. Verify objects and RLS flags

```powershell
docker compose exec -T db psql -U postgres -d postgres -c "\dt legal_*"
docker compose exec -T db psql -U postgres -d postgres -c "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname IN ('legal_document','legal_chunk');"
docker compose exec -T db psql -U postgres -d postgres -c "SELECT tablename, policyname, cmd FROM pg_policies WHERE tablename IN ('legal_document','legal_chunk') ORDER BY tablename, policyname;"
```

Expected: both tables have `relrowsecurity=t`, `relforcerowsecurity=t`.

## 5. RLS smoke

```powershell
Get-Content .\db\tests\rls_smoke.sql | docker compose exec -T db psql -U postgres -d postgres -v ON_ERROR_STOP=1
```

Expected behavior with current policy:
- `no_matter_*`: only `SRC-PUBLIC-1` visible (public rows allowed without matter context).
- `matter1_*`: `SRC-PUBLIC-1`, `SRC-PRIV-1` visible; `SRC-CONF-2` not visible.
- `matter2_*`: `SRC-PUBLIC-1`, `SRC-CONF-2` visible; `SRC-PRIV-1` not visible.

If you want strict fail-closed for all rows (including public), remove `privilege='public' OR (...)` and keep only matter match.

## 6. Phase 2 vectorizer (manual, after checks)

```powershell
docker compose exec -T ollama ollama pull bge-m3
```

Create vectorizer only after confirming model/dimensions:

```sql
SELECT ai.create_vectorizer(
  'legal_chunk'::regclass,
  loading    => ai.loading_column(column_name => 'content'),
  embedding  => ai.embedding_ollama(model => 'bge-m3', dimensions => 1024, base_url => 'http://ollama:11434'),
  chunking   => ai.chunking_none(),
  formatting => ai.formatting_python_template('Jurisdiction: $jurisdiction\nLanguage: $language\nLegal system: $legal_system\n\n$chunk'),
  scheduling => ai.scheduling_timescaledb(schedule_interval => interval '5 minutes'),
  processing => ai.processing_default(batch_size => 50, concurrency => 1),
  indexing   => ai.indexing_diskann(min_rows => 100000),
  grant_to   => ai.grant_to('legal_app', 'legal_vectorizer')
);
```

Then inspect:

```sql
SELECT * FROM ai.vectorizer_status;
-- SELECT ai.vectorizer_queue_pending(<id>, exact_count=>true);
```

## 7. pgai destination RLS review (required)

pgai creates destination store/view objects. Do not assume source-table RLS protects them. After vectorizer creation:
- identify generated store/view names and columns;
- confirm join key to `legal_chunk`;
- apply `ENABLE/FORCE RLS` and matter policies on destination as needed;
- test as `legal_rls_test`.

## 8. Evidence

Save outputs under `docs/architecture/evidence/` (gitignored if containing secrets).
