from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

import psycopg

DEFAULT_SCHEMA = "legal_platform"


def load_env(path: Path = Path(".env.local")) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        env[k] = v
    return env


def get_db_url(cli_url: str | None) -> str:
    if cli_url:
        return cli_url
    env = load_env()
    return (
        os.getenv("ORM_POSTGRES_URL")
        or os.getenv("ORM_PRISMA_DATABASE_URL")
        or os.getenv("DATABASE_URL_SYNC")
        or os.getenv("DATABASE_URL")
        or env.get("ORM_POSTGRES_URL")
        or env.get("ORM_PRISMA_DATABASE_URL")
        or env.get("DATABASE_URL_SYNC")
        or env.get("DATABASE_URL")
        or ""
    )


def build_sql(schema: str) -> str:
    s = schema
    return f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS {s};

CREATE TABLE IF NOT EXISTS {s}.organizations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  jurisdiction text,
  settings jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS {s}.users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email text NOT NULL UNIQUE,
  full_name text,
  password_hash text,
  role text NOT NULL DEFAULT 'lawyer',
  is_active boolean NOT NULL DEFAULT true,
  last_login timestamptz,
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS {s}.clients (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid REFERENCES {s}.organizations(id),
  name text NOT NULL,
  jurisdiction text,
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS {s}.matters (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid REFERENCES {s}.organizations(id),
  client_id uuid REFERENCES {s}.clients(id),
  title text NOT NULL,
  description text,
  jurisdiction text NOT NULL DEFAULT 'MY',
  legal_system text NOT NULL DEFAULT 'common_law',
  language text NOT NULL DEFAULT 'en',
  status text NOT NULL DEFAULT 'intake',
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_by text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS {s}.organization_members (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES {s}.organizations(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES {s}.users(id) ON DELETE CASCADE,
  role text NOT NULL DEFAULT 'lawyer',
  joined_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(organization_id, user_id)
);

CREATE TABLE IF NOT EXISTS {s}.matter_members (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  matter_id uuid NOT NULL REFERENCES {s}.matters(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES {s}.users(id) ON DELETE CASCADE,
  role text NOT NULL DEFAULT 'member',
  permissions jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  joined_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(matter_id, user_id)
);

CREATE TABLE IF NOT EXISTS {s}.document_records (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  matter_id uuid NOT NULL REFERENCES {s}.matters(id),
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
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_document_records_matter_id ON {s}.document_records(matter_id);
CREATE INDEX IF NOT EXISTS ix_document_records_sha256 ON {s}.document_records(sha256);

CREATE TABLE IF NOT EXISTS {s}.agent_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  matter_id uuid NOT NULL REFERENCES {s}.matters(id),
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
  result jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  error text,
  created_by text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_agent_runs_matter_id ON {s}.agent_runs(matter_id);

CREATE TABLE IF NOT EXISTS {s}.agent_steps (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id uuid NOT NULL REFERENCES {s}.agent_runs(id) ON DELETE CASCADE,
  step_no integer NOT NULL,
  action_name text NOT NULL,
  action_args jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  observation jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  finding jsonb,
  severity text NOT NULL DEFAULT 'low',
  tokens_used integer NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_agent_steps_run_id ON {s}.agent_steps(run_id);

CREATE TABLE IF NOT EXISTS {s}.audit_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type text NOT NULL,
  actor_id text,
  matter_id uuid,
  run_id uuid,
  payload jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  prev_hash text,
  event_hash text,
  created_at timestamptz NOT NULL DEFAULT now(),
  note text
);
CREATE INDEX IF NOT EXISTS ix_audit_events_matter_id ON {s}.audit_events(matter_id);

CREATE TABLE IF NOT EXISTS {s}.legal_document (
  id bigserial PRIMARY KEY,
  matter_id uuid NOT NULL,
  doc_type text NOT NULL DEFAULT 'other',
  jurisdiction text NOT NULL DEFAULT 'MY',
  legal_system text NOT NULL DEFAULT 'common_law',
  language text NOT NULL DEFAULT 'en',
  court text,
  decision_date date,
  in_force boolean NOT NULL DEFAULT true,
  privilege text NOT NULL DEFAULT 'public',
  source_id text NOT NULL,
  citation text,
  title text,
  body text NOT NULL,
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  search_tsv tsvector GENERATED ALWAYS AS (
    to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(body,''))
  ) STORED,
  UNIQUE(matter_id, source_id)
);
CREATE INDEX IF NOT EXISTS legal_document_search_tsv_idx
  ON {s}.legal_document USING gin(search_tsv);
CREATE INDEX IF NOT EXISTS legal_document_body_trgm_idx
  ON {s}.legal_document USING gin(body gin_trgm_ops);
CREATE INDEX IF NOT EXISTS legal_document_matter_idx
  ON {s}.legal_document(matter_id);

CREATE TABLE IF NOT EXISTS {s}.legal_chunk (
  id bigserial PRIMARY KEY,
  document_id bigint NOT NULL REFERENCES {s}.legal_document(id) ON DELETE CASCADE,
  matter_id uuid NOT NULL,
  jurisdiction text NOT NULL DEFAULT 'MY',
  legal_system text NOT NULL DEFAULT 'common_law',
  language text NOT NULL DEFAULT 'en',
  in_force boolean NOT NULL DEFAULT true,
  privilege text NOT NULL DEFAULT 'public',
  chunk_index integer NOT NULL DEFAULT 0,
  paragraph_ref text,
  page_ref integer,
  content text NOT NULL,
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  embedding vector(1024),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  search_tsv tsvector GENERATED ALWAYS AS (to_tsvector('simple', coalesce(content,''))) STORED,
  UNIQUE(document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS legal_chunk_search_tsv_idx ON {s}.legal_chunk USING gin(search_tsv);
CREATE INDEX IF NOT EXISTS legal_chunk_content_trgm_idx
  ON {s}.legal_chunk USING gin(content gin_trgm_ops);
CREATE INDEX IF NOT EXISTS legal_chunk_matter_idx
  ON {s}.legal_chunk(matter_id);

CREATE TABLE IF NOT EXISTS {s}.citation_edge (
  from_doc bigint NOT NULL REFERENCES {s}.legal_document(id) ON DELETE CASCADE,
  to_doc bigint NOT NULL REFERENCES {s}.legal_document(id) ON DELETE CASCADE,
  relation text NOT NULL,
  meta jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (from_doc, to_doc, relation)
);

CREATE TABLE IF NOT EXISTS {s}.human_approvals (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id uuid NOT NULL REFERENCES {s}.agent_runs(id) ON DELETE CASCADE,
  matter_id uuid NOT NULL REFERENCES {s}.matters(id),
  action text NOT NULL,
  payload jsonb NOT NULL DEFAULT '{{}}'::jsonb,
  status text NOT NULL DEFAULT 'pending',
  requested_by text,
  reviewer_id text,
  reviewed_at timestamptz,
  notes text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_human_approvals_run_id ON {s}.human_approvals(run_id);
CREATE INDEX IF NOT EXISTS ix_human_approvals_status ON {s}.human_approvals(status);

CREATE TABLE IF NOT EXISTS {s}.acts (
  id serial PRIMARY KEY,
  act_number integer NOT NULL UNIQUE,
  title text NOT NULL,
  source_url text NOT NULL,
  pdf_url text,
  full_text text NOT NULL,
  fetched_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS {s}.acts_embeddings (
  id serial PRIMARY KEY,
  source_id integer NOT NULL REFERENCES {s}.acts(id) ON DELETE CASCADE,
  chunk text NOT NULL,
  embedding vector(1024)
);
CREATE INDEX IF NOT EXISTS ix_acts_embeddings_source_id ON {s}.acts_embeddings(source_id);
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Apply additive legal_platform schema to live DB (non-destructive)."
    )
    parser.add_argument("--db-url", default=None)
    parser.add_argument("--schema", default=os.getenv("DB_SCHEMA", DEFAULT_SCHEMA))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    url = get_db_url(args.db_url)
    if not url:
        raise SystemExit(
            "No DB URL found. Set ORM_POSTGRES_URL/ORM_PRISMA_DATABASE_URL/"
            "DATABASE_URL_SYNC or pass --db-url."
        )

    sql = build_sql(args.schema)
    if args.dry_run:
        print(f"DRY_RUN schema={args.schema} sql_chars={len(sql)}")
        return 0

    with psycopg.connect(url, autocommit=True, connect_timeout=30) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)  # type: ignore[arg-type]
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema=%s ORDER BY table_name",
                (args.schema,),
            )
            tables = [r[0] for r in cur.fetchall()]
            print("SCHEMA=" + args.schema)
            print("TABLES=" + ",".join(tables))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
