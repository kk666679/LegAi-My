-- RLS smoke test for legal_platform (additive coexistence schema)
-- Run as superuser/admin for setup, then verify as legal_rls_test.
-- This script is non-destructive to Prisma public tables.

\set ON_ERROR_STOP on

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'legal_rls_test') THEN
    CREATE ROLE legal_rls_test LOGIN PASSWORD 'CHANGE_ME_RLS_TEST' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
  END IF;
END $$;

GRANT USAGE ON SCHEMA legal_platform TO legal_rls_test;
GRANT SELECT ON legal_platform.legal_document, legal_platform.legal_chunk TO legal_rls_test;

-- Enable RLS on target tables if not already enabled (idempotent, additive)
ALTER TABLE legal_platform.legal_document ENABLE ROW LEVEL SECURITY;
ALTER TABLE legal_platform.legal_document FORCE ROW LEVEL SECURITY;
ALTER TABLE legal_platform.legal_chunk ENABLE ROW LEVEL SECURITY;
ALTER TABLE legal_platform.legal_chunk FORCE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM pg_policies WHERE schemaname='legal_platform' AND tablename='legal_document' AND policyname='legal_document_matter_select'
  ) THEN
    CREATE POLICY legal_document_matter_select ON legal_platform.legal_document
      FOR SELECT USING (
        privilege = 'public'
        OR (
          NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
          AND matter_id = current_setting('app.matter_id', true)::uuid
        )
      );
  END IF;
  IF NOT EXISTS (
    SELECT 1 FROM pg_policies WHERE schemaname='legal_platform' AND tablename='legal_chunk' AND policyname='legal_chunk_matter_select'
  ) THEN
    CREATE POLICY legal_chunk_matter_select ON legal_platform.legal_chunk
      FOR SELECT USING (
        privilege = 'public'
        OR (
          NULLIF(current_setting('app.matter_id', true), '') IS NOT NULL
          AND matter_id = current_setting('app.matter_id', true)::uuid
        )
      );
  END IF;
END $$;

BEGIN;
INSERT INTO legal_platform.legal_document (matter_id, doc_type, jurisdiction, legal_system, language, privilege, source_id, body)
VALUES
  ('00000000-0000-0000-0000-000000000001', 'statute', 'MY', 'common_law', 'en', 'public', 'SRC-PUBLIC-1', 'Public statute text'),
  ('00000000-0000-0000-0000-000000000001', 'memo', 'MY', 'common_law', 'en', 'privileged', 'SRC-PRIV-1', 'Privileged memo text'),
  ('00000000-0000-0000-0000-000000000002', 'contract', 'SG', 'common_law', 'en', 'confidential', 'SRC-CONF-2', 'Confidential contract text')
ON CONFLICT (matter_id, source_id) DO NOTHING;

INSERT INTO legal_platform.legal_chunk (document_id, matter_id, jurisdiction, legal_system, language, in_force, privilege, chunk_index, content)
SELECT d.id, d.matter_id, d.jurisdiction, d.legal_system, d.language, d.in_force, d.privilege, 0, d.body
FROM legal_platform.legal_document d
WHERE d.source_id IN ('SRC-PUBLIC-1','SRC-PRIV-1','SRC-CONF-2')
ON CONFLICT (document_id, chunk_index) DO NOTHING;
COMMIT;

SET ROLE legal_rls_test;
RESET app.matter_id;

SELECT 'no_matter_docs' AS case_name, count(*) AS visible_rows, array_agg(source_id ORDER BY source_id) AS sources
FROM legal_platform.legal_document
WHERE source_id IN ('SRC-PUBLIC-1','SRC-PRIV-1','SRC-CONF-2');

SELECT 'no_matter_chunks' AS case_name, count(*) AS visible_rows
FROM legal_platform.legal_chunk c
JOIN legal_platform.legal_document d ON d.id=c.document_id
WHERE d.source_id IN ('SRC-PUBLIC-1','SRC-PRIV-1','SRC-CONF-2');

BEGIN;
SELECT set_config('app.matter_id', '00000000-0000-0000-0000-000000000001', true);
SELECT 'matter1_docs' AS case_name, count(*) AS visible_rows, array_agg(source_id ORDER BY source_id) AS sources
FROM legal_platform.legal_document
WHERE source_id IN ('SRC-PUBLIC-1','SRC-PRIV-1','SRC-CONF-2');
COMMIT;

BEGIN;
SELECT set_config('app.matter_id', '00000000-0000-0000-0000-000000000002', true);
SELECT 'matter2_docs' AS case_name, count(*) AS visible_rows, array_agg(source_id ORDER BY source_id) AS sources
FROM legal_platform.legal_document
WHERE source_id IN ('SRC-PUBLIC-1','SRC-PRIV-1','SRC-CONF-2');
COMMIT;

RESET ROLE;
