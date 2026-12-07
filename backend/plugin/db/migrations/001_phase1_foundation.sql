-- Phase 1 foundation: additive legal_platform baseline (non-destructive, coexistence-safe).
-- Target: PostgreSQL 16/17. Safe to run on live Prisma DB: creates only legal_platform objects.
-- DO NOT apply destructive changes to Prisma-owned public tables.
-- Runtime verification required after execution.

BEGIN;

-- Extensions (idempotent; skip unavailable optional extensions gracefully in ops runbooks)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS legal_platform;

-- Core identity / tenancy
CREATE TABLE IF NOT EXISTS legal_platform.organizations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  jurisdiction text,
  settings jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS legal_platform.users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email text NOT NULL UNIQUE,
  full_name text,
  password_hash text,
  role text NOT NULL DEFAULT 'lawyer',
  is_active boolean NOT NULL DEFAULT true,
  last_login timestamptz,
  meta jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS legal_platform.clients (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid REFERENCES legal_platform.organizations(id),
  name text NOT NULL,
  jurisdiction text,
  meta jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS legal_platform.matters (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid REFERENCES legal_platform.organizations(id),
  client_id uuid REFERENCES legal_platform.clients(id),
  title text NOT NULL,
  description text,
  jurisdiction text NOT NULL DEFAULT 'MY',
  legal_system text NOT NULL DEFAULT 'common_law',
  language text NOT NULL DEFAULT 'en',
  status text NOT NULL DEFAULT 'intake',
  meta jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_by text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS legal_platform.organization_members (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES legal_platform.organizations(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES legal_platform.users(id) ON DELETE CASCADE,
  role text NOT NULL DEFAULT 'lawyer',
  joined_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (organization_id, user_id)
);

CREATE TABLE IF NOT EXISTS legal_platform.matter_members (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  matter_id uuid NOT NULL REFERENCES legal_platform.matters(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES legal_platform.users(id) ON DELETE CASCADE,
  role text NOT NULL DEFAULT 'member',
  permissions jsonb NOT NULL DEFAULT '{}'::jsonb,
  joined_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (matter_id, user_id)
);

-- Document / retrieval
CREATE TABLE IF NOT EXISTS legal_platform.document_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  matter_id uuid NOT NULL REFERENCES legal_platform.matters(id),
  storage_uri text NOT NULL,
  sha256 text NOT NULL,
  filename text NOT NULL,
  content_type text,
  doc_type text NOT NULL DEFAULT 'other',
  jurisdiction text NOT NULL DEFAULT 'MY',
  language text NOT NULL DEFAULT 'en',
  privilege text NOT NULL DEFAULT 'confidential',
  in_force boolean NOT NULL DEFAULT true,
  source_id text,
  legal_document_id bigint,
  meta jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_document_records_matter_id ON legal_platform.document_records(matter_id);
CREATE INDEX IF NOT EXISTS ix_document_records_sha256 ON legal_platform.document_records(sha256);

CREATE TABLE IF NOT EXISTS legal_platform.legal_document (
  id            bigserial PRIMARY KEY,
  matter_id     uuid NOT NULL,
  doc_type      text NOT NULL CHECK (doc_type IN ('statute','judgment','contract','memo','regulation','filing','kb_section','other')),
  jurisdiction  text NOT NULL,
  legal_system  text NOT NULL CHECK (legal_system IN ('common_law','civil_law','mixed','religious','customary','other')),
  language      text NOT NULL,
  court         text,
  decision_date date,
  in_force      boolean NOT NULL DEFAULT true,
  privilege     text NOT NULL DEFAULT 'public' CHECK (privilege IN ('public','confidential','privileged','work_product')),
  source_id     text NOT NULL,
  citation      text,
  title         text,
  body          text NOT NULL,
  meta          jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  search_tsv    tsvector GENERATED ALWAYS AS (to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(body,''))) STORED,
  CONSTRAINT legal_document_matter_source_uniq UNIQUE (matter_id, source_id)
);
CREATE INDEX IF NOT EXISTS legal_document_matter_jurisdiction_idx ON legal_platform.legal_document (matter_id, jurisdiction, in_force, privilege);
CREATE INDEX IF NOT EXISTS legal_document_search_tsv_idx ON legal_platform.legal_document USING gin (search_tsv);
CREATE INDEX IF NOT EXISTS legal_document_body_trgm_idx ON legal_platform.legal_document USING gin (body gin_trgm_ops);

CREATE TABLE IF NOT EXISTS legal_platform.legal_chunk (
  id            bigserial PRIMARY KEY,
  document_id   bigint NOT NULL REFERENCES legal_platform.legal_document(id) ON DELETE CASCADE,
  matter_id     uuid NOT NULL,
  jurisdiction  text NOT NULL,
  legal_system  text NOT NULL,
  language      text NOT NULL,
  in_force      boolean NOT NULL DEFAULT true,
  privilege     text NOT NULL DEFAULT 'public' CHECK (privilege IN ('public','confidential','privileged','work_product')),
  chunk_index   int NOT NULL CHECK (chunk_index >= 0),
  paragraph_ref text,
  page_ref      int,
  content       text NOT NULL,
  meta          jsonb NOT NULL DEFAULT '{}'::jsonb,
  embedding     vector(1024),
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  search_tsv    tsvector GENERATED ALWAYS AS (to_tsvector('simple', coalesce(content,''))) STORED,
  CONSTRAINT legal_chunk_document_chunk_uniq UNIQUE (document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS legal_chunk_filter_idx ON legal_platform.legal_chunk (matter_id, jurisdiction, in_force, privilege);
CREATE INDEX IF NOT EXISTS legal_chunk_search_tsv_idx ON legal_platform.legal_chunk USING gin (search_tsv);
CREATE INDEX IF NOT EXISTS legal_chunk_content_trgm_idx ON legal_platform.legal_chunk USING gin (content gin_trgm_ops);

CREATE TABLE IF NOT EXISTS legal_platform.citation_edge (
  from_doc   bigint NOT NULL REFERENCES legal_platform.legal_document(id) ON DELETE CASCADE,
  to_doc     bigint NOT NULL REFERENCES legal_platform.legal_document(id) ON DELETE CASCADE,
  relation   text NOT NULL CHECK (relation IN ('cites','distinguishes','overrules','amends','follows','applies')),
  meta       jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (from_doc, to_doc, relation),
  CONSTRAINT citation_edge_no_self CHECK (from_doc <> to_doc)
);

-- Agent / audit
CREATE TABLE IF NOT EXISTS legal_platform.agent_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  matter_id uuid NOT NULL REFERENCES legal_platform.matters(id),
  agent_type text NOT NULL,
  goal text NOT NULL,
  status text NOT NULL DEFAULT 'queued',
  severity text NOT NULL DEFAULT 'low',
  needs_human_review boolean NOT NULL DEFAULT false,
  draft_only boolean NOT NULL DEFAULT true,
  started_at timestamptz,
  completed_at timestamptz,
  tokens_used integer NOT NULL DEFAULT 0,
  steps_count integer NOT NULL DEFAULT 0,
  result jsonb NOT NULL DEFAULT '{}'::jsonb,
  error text,
  created_by text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_agent_runs_matter_id ON legal_platform.agent_runs(matter_id);

CREATE TABLE IF NOT EXISTS legal_platform.agent_steps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id uuid NOT NULL REFERENCES legal_platform.agent_runs(id) ON DELETE CASCADE,
  step_no integer NOT NULL,
  action_name text NOT NULL,
  action_args jsonb NOT NULL DEFAULT '{}'::jsonb,
  observation jsonb NOT NULL DEFAULT '{}'::jsonb,
  finding jsonb,
  severity text NOT NULL DEFAULT 'low',
  tokens_used integer NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_agent_steps_run_id ON legal_platform.agent_steps(run_id);

CREATE TABLE IF NOT EXISTS legal_platform.audit_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type text NOT NULL,
  actor_id text,
  matter_id uuid,
  run_id uuid,
  payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  prev_hash text,
  event_hash text,
  created_at timestamptz NOT NULL DEFAULT now(),
  note text
);
CREATE INDEX IF NOT EXISTS ix_audit_events_matter_id ON legal_platform.audit_events(matter_id);

CREATE TABLE IF NOT EXISTS legal_platform.human_approvals (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id uuid NOT NULL REFERENCES legal_platform.agent_runs(id) ON DELETE CASCADE,
  matter_id uuid NOT NULL REFERENCES legal_platform.matters(id),
  action text NOT NULL,
  payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  status text NOT NULL DEFAULT 'pending',
  requested_by text,
  reviewer_id text,
  reviewed_at timestamptz,
  notes text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_human_approvals_run_id ON legal_platform.human_approvals(run_id);
CREATE INDEX IF NOT EXISTS ix_human_approvals_status ON legal_platform.human_approvals(status);

-- Acts corpus
CREATE TABLE IF NOT EXISTS legal_platform.acts (
  id serial PRIMARY KEY,
  act_number integer NOT NULL UNIQUE,
  title text NOT NULL,
  source_url text NOT NULL,
  pdf_url text,
  full_text text NOT NULL,
  fetched_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS legal_platform.acts_embeddings (
  id serial PRIMARY KEY,
  source_id integer NOT NULL REFERENCES legal_platform.acts(id) ON DELETE CASCADE,
  chunk text NOT NULL,
  embedding vector(1024)
);
CREATE INDEX IF NOT EXISTS ix_acts_embeddings_source_id ON legal_platform.acts_embeddings(source_id);

COMMIT;

DROP TRIGGER IF EXISTS legal_chunk_set_updated_at ON legal_chunk;
CREATE TRIGGER legal_chunk_set_updated_at
BEFORE UPDATE ON legal_chunk
FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ---------------------------------------------------------------------------
-- RLS: fail closed when app.matter_id is missing/invalid.
-- ---------------------------------------------------------------------------
ALTER TABLE legal_document ENABLE ROW LEVEL SECURITY;
ALTER TABLE legal_document FORCE ROW LEVEL SECURITY;
ALTER TABLE legal_chunk ENABLE ROW LEVEL SECURITY;
ALTER TABLE legal_chunk FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS legal_document_matter_select ON legal_document;
CREATE POLICY legal_document_matter_select ON legal_document
FOR SELECT
USING (
  privilege = 'public'
  OR (
    NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
    AND matter_id = current_setting('app.matter_id', true)::uuid
  )
);

DROP POLICY IF EXISTS legal_document_matter_write ON legal_document;
CREATE POLICY legal_document_matter_write ON legal_document
FOR ALL
USING (
  NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
  AND matter_id = current_setting('app.matter_id', true)::uuid
)
WITH CHECK (
  NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
  AND matter_id = current_setting('app.matter_id', true)::uuid
);

DROP POLICY IF EXISTS legal_chunk_matter_select ON legal_chunk;
CREATE POLICY legal_chunk_matter_select ON legal_chunk
FOR SELECT
USING (
  privilege = 'public'
  OR (
    NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
    AND matter_id = current_setting('app.matter_id', true)::uuid
  )
);

DROP POLICY IF EXISTS legal_chunk_matter_write ON legal_chunk;
CREATE POLICY legal_chunk_matter_write ON legal_chunk
FOR ALL
USING (
  NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
  AND matter_id = current_setting('app.matter_id', true)::uuid
)
WITH CHECK (
  NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
  AND matter_id = current_setting('app.matter_id', true)::uuid
);

-- ---------------------------------------------------------------------------
-- Grants (least privilege). Vectorizer worker may need broader table grants;
-- review after ai.create_vectorizer creates destination objects.
-- ---------------------------------------------------------------------------
GRANT USAGE ON SCHEMA public TO legal_app, legal_vectorizer, legal_rls_test;
GRANT SELECT, INSERT, UPDATE, DELETE ON legal_document, legal_chunk, citation_edge TO legal_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legal_app;

GRANT SELECT, INSERT, UPDATE, DELETE ON legal_document, legal_chunk, citation_edge TO legal_vectorizer;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legal_vectorizer;
GRANT USAGE ON SCHEMA ai TO legal_vectorizer;
GRANT SELECT ON ALL TABLES IN SCHEMA ai TO legal_vectorizer;

GRANT SELECT ON legal_document, legal_chunk, citation_edge TO legal_rls_test;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legal_rls_test;

COMMIT;

-- ---------------------------------------------------------------------------
-- Phase 2 (RUN MANUALLY after model pull + schema verification)
-- ---------------------------------------------------------------------------
-- Verify bge-m3 is available: ollama pull bge-m3
-- Verify embedding dimension is 1024 before creating vectorizer.
--
-- SELECT ai.create_vectorizer(
--   'legal_chunk'::regclass,
--   loading    => ai.loading_column(column_name => 'content'),
--   embedding  => ai.embedding_ollama(model => 'bge-m3', dimensions => 1024, base_url => 'http://ollama:11434'),
--   chunking   => ai.chunking_none(),
--   formatting => ai.formatting_python_template('Jurisdiction: $jurisdiction\nLanguage: $language\nLegal system: $legal_system\n\n$chunk'),
--   scheduling => ai.scheduling_timescaledb(schedule_interval => interval '5 minutes'),
--   processing => ai.processing_default(batch_size => 50, concurrency => 1),
--   indexing   => ai.indexing_diskann(min_rows => 100000),
--   grant_to   => ai.grant_to('legal_app', 'legal_vectorizer')
-- );
--
-- After vectorizer creation, inspect generated store/view:
--   \d+ legal_chunk_embedding_store   -- name may vary; verify
--   SELECT * FROM ai.vectorizer_status;
--   SELECT ai.vectorizer_queue_pending(<id>, exact_count=>true);
--
-- RLS note: pgai-managed destination tables/views require explicit review.
-- If needed, enable/force RLS and add matter-scoped policies using the source
-- PK join back to legal_chunk.matter_id/privilege.
