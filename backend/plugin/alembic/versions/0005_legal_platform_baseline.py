"""additive legal_platform baseline

Revision ID: 0005_legal_platform_baseline
Revises: 0004_rbac
Create Date: 2026-11-28

Additive, idempotent baseline for live Prisma coexistence.
- Creates/verifies legal_platform schema and app tables.
- Does NOT touch Prisma-owned public tables.
- Safe to rerun on DBs where tables were already applied manually.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_legal_platform_baseline"
down_revision = "0004_rbac"
branch_labels = None
depends_on = None

SCHEMA = "legal_platform"


def _has_table(insp, name: str, schema: str = SCHEMA) -> bool:
    return insp.has_table(name, schema=schema)


def _has_index(insp, table: str, index: str, schema: str = SCHEMA) -> bool:
    try:
        return any(i.get("name") == index for i in insp.get_indexes(table, schema=schema))
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    op.execute(sa.text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    if not _has_table(insp, "organizations"):
        op.create_table(
            "organizations",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.Text(), nullable=False),
            sa.Column("jurisdiction", sa.Text()),
            sa.Column("settings", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "users"):
        op.create_table(
            "users",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("email", sa.Text(), nullable=False),
            sa.Column("full_name", sa.Text()),
            sa.Column("password_hash", sa.Text()),
            sa.Column("role", sa.Text(), nullable=False, server_default="lawyer"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("last_login", sa.DateTime(timezone=True)),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("email", name="uq_users_email"),
            schema=SCHEMA,
        )

    if not _has_table(insp, "clients"):
        op.create_table(
            "clients",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.organizations.id"), nullable=True),
            sa.Column("name", sa.Text(), nullable=False),
            sa.Column("jurisdiction", sa.Text()),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "matters"):
        op.create_table(
            "matters",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.organizations.id"), nullable=True),
            sa.Column("client_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.clients.id"), nullable=True),
            sa.Column("title", sa.Text(), nullable=False),
            sa.Column("description", sa.Text()),
            sa.Column("jurisdiction", sa.Text(), nullable=False, server_default="MY"),
            sa.Column("legal_system", sa.Text(), nullable=False, server_default="common_law"),
            sa.Column("language", sa.Text(), nullable=False, server_default="en"),
            sa.Column("status", sa.Text(), nullable=False, server_default="intake"),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_by", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "organization_members"):
        op.create_table(
            "organization_members",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.organizations.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.Text(), nullable=False, server_default="lawyer"),
            sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("organization_id", "user_id", name="uq_organization_members_org_user"),
            schema=SCHEMA,
        )

    if not _has_table(insp, "matter_members"):
        op.create_table(
            "matter_members",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("matter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.matters.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("role", sa.Text(), nullable=False, server_default="member"),
            sa.Column("permissions", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("joined_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("matter_id", "user_id", name="uq_matter_members_matter_user"),
            schema=SCHEMA,
        )

    if not _has_table(insp, "document_records"):
        op.create_table(
            "document_records",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("matter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.matters.id"), nullable=False),
            sa.Column("storage_uri", sa.Text(), nullable=False),
            sa.Column("sha256", sa.Text(), nullable=False),
            sa.Column("filename", sa.Text(), nullable=False),
            sa.Column("content_type", sa.Text()),
            sa.Column("doc_type", sa.Text(), nullable=False, server_default="other"),
            sa.Column("jurisdiction", sa.Text(), nullable=False, server_default="MY"),
            sa.Column("language", sa.Text(), nullable=False, server_default="en"),
            sa.Column("privilege", sa.Text(), nullable=False, server_default="confidential"),
            sa.Column("in_force", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("source_id", sa.Text()),
            sa.Column("legal_document_id", sa.BigInteger()),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "agent_runs"):
        op.create_table(
            "agent_runs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("matter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.matters.id"), nullable=False),
            sa.Column("agent_type", sa.Text(), nullable=False),
            sa.Column("goal", sa.Text(), nullable=False),
            sa.Column("status", sa.Text(), nullable=False, server_default="queued"),
            sa.Column("severity", sa.Text(), nullable=False, server_default="low"),
            sa.Column("needs_human_review", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("draft_only", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("completed_at", sa.DateTime(timezone=True)),
            sa.Column("tokens_used", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("steps_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("result", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("error", sa.Text()),
            sa.Column("created_by", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "agent_steps"):
        op.create_table(
            "agent_steps",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey(f"{SCHEMA}.agent_runs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("step_no", sa.Integer(), nullable=False),
            sa.Column("action_name", sa.Text(), nullable=False),
            sa.Column("action_args", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("observation", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("finding", postgresql.JSONB()),
            sa.Column("severity", sa.Text(), nullable=False, server_default="low"),
            sa.Column("tokens_used", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "audit_events"):
        op.create_table(
            "audit_events",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("event_type", sa.Text(), nullable=False),
            sa.Column("actor_id", sa.Text()),
            sa.Column("matter_id", postgresql.UUID(as_uuid=True)),
            sa.Column("run_id", postgresql.UUID(as_uuid=True)),
            sa.Column("payload", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("prev_hash", sa.Text()),
            sa.Column("event_hash", sa.Text()),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("note", sa.Text()),
            schema=SCHEMA,
        )

    if not _has_table(insp, "legal_document"):
        op.create_table(
            "legal_document",
            sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
            sa.Column("matter_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("doc_type", sa.Text(), nullable=False, server_default="other"),
            sa.Column("jurisdiction", sa.Text(), nullable=False, server_default="MY"),
            sa.Column("legal_system", sa.Text(), nullable=False, server_default="common_law"),
            sa.Column("language", sa.Text(), nullable=False, server_default="en"),
            sa.Column("court", sa.Text()),
            sa.Column("decision_date", sa.Date()),
            sa.Column("in_force", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("privilege", sa.Text(), nullable=False, server_default="public"),
            sa.Column("source_id", sa.Text(), nullable=False),
            sa.Column("citation", sa.Text()),
            sa.Column("title", sa.Text()),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("matter_id", "source_id", name="uq_legal_document_matter_source"),
            schema=SCHEMA,
        )
        op.execute(sa.text(f"""
            ALTER TABLE "{SCHEMA}".legal_document
            ADD COLUMN IF NOT EXISTS search_tsv tsvector
            GENERATED ALWAYS AS (to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(body,''))) STORED
        """))
    else:
        # Ensure generated column exists on pre-existing table
        op.execute(sa.text(f"""
            ALTER TABLE "{SCHEMA}".legal_document
            ADD COLUMN IF NOT EXISTS search_tsv tsvector
            GENERATED ALWAYS AS (to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(body,''))) STORED
        """))

    if not _has_table(insp, "legal_chunk"):
        op.create_table(
            "legal_chunk",
            sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
            sa.Column("document_id", sa.BigInteger(), sa.ForeignKey(f"{SCHEMA}.legal_document.id", ondelete="CASCADE"), nullable=False),
            sa.Column("matter_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("jurisdiction", sa.Text(), nullable=False, server_default="MY"),
            sa.Column("legal_system", sa.Text(), nullable=False, server_default="common_law"),
            sa.Column("language", sa.Text(), nullable=False, server_default="en"),
            sa.Column("in_force", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("privilege", sa.Text(), nullable=False, server_default="public"),
            sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("paragraph_ref", sa.Text()),
            sa.Column("page_ref", sa.Integer()),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("embedding", postgresql.ARRAY(sa.Float()), nullable=True),  # optional; pgvector handled separately
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("document_id", "chunk_index", name="uq_legal_chunk_doc_chunk"),
            schema=SCHEMA,
        )
        op.execute(sa.text(f"""
            ALTER TABLE "{SCHEMA}".legal_chunk
            ADD COLUMN IF NOT EXISTS search_tsv tsvector
            GENERATED ALWAYS AS (to_tsvector('simple', coalesce(content,''))) STORED
        """))
    else:
        op.execute(sa.text(f"""
            ALTER TABLE "{SCHEMA}".legal_chunk
            ADD COLUMN IF NOT EXISTS search_tsv tsvector
            GENERATED ALWAYS AS (to_tsvector('simple', coalesce(content,''))) STORED
        """))
        op.execute(sa.text(f'ALTER TABLE "{SCHEMA}".legal_chunk ADD COLUMN IF NOT EXISTS embedding vector(1024)'))

    # Ensure embedding column type is vector(1024) when pgvector present; tolerate absence.
    op.execute(sa.text(f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_type WHERE typname='vector') THEN
                IF EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema='{SCHEMA}' AND table_name='legal_chunk' AND column_name='embedding'
                      AND udt_name <> 'vector'
                ) THEN
                    ALTER TABLE "{SCHEMA}".legal_chunk DROP COLUMN embedding;
                    ALTER TABLE "{SCHEMA}".legal_chunk ADD COLUMN embedding vector(1024);
                ELSIF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema='{SCHEMA}' AND table_name='legal_chunk' AND column_name='embedding'
                ) THEN
                    ALTER TABLE "{SCHEMA}".legal_chunk ADD COLUMN embedding vector(1024);
                END IF;
            END IF;
        END $$;
    """))

    if not _has_table(insp, "citation_edge"):
        op.create_table(
            "citation_edge",
            sa.Column("from_doc", sa.BigInteger(), sa.ForeignKey(f"{SCHEMA}.legal_document.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("to_doc", sa.BigInteger(), sa.ForeignKey(f"{SCHEMA}.legal_document.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("relation", sa.Text(), primary_key=True),
            sa.Column("meta", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )

    if not _has_table(insp, "acts"):
        op.create_table(
            "acts",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("act_number", sa.Integer(), nullable=False),
            sa.Column("title", sa.Text(), nullable=False),
            sa.Column("source_url", sa.Text(), nullable=False),
            sa.Column("pdf_url", sa.Text()),
            sa.Column("full_text", sa.Text(), nullable=False),
            sa.Column("fetched_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("act_number", name="uq_acts_act_number"),
            schema=SCHEMA,
        )

    if not _has_table(insp, "acts_embeddings"):
        op.create_table(
            "acts_embeddings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("source_id", sa.Integer(), sa.ForeignKey(f"{SCHEMA}.acts.id", ondelete="CASCADE"), nullable=False),
            sa.Column("chunk", sa.Text(), nullable=False),
            sa.Column("embedding", postgresql.ARRAY(sa.Float()), nullable=True),
            schema=SCHEMA,
        )
    op.execute(sa.text(f"""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_type WHERE typname='vector') THEN
                IF EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema='{SCHEMA}' AND table_name='acts_embeddings' AND column_name='embedding'
                      AND udt_name <> 'vector'
                ) THEN
                    ALTER TABLE "{SCHEMA}".acts_embeddings DROP COLUMN embedding;
                    ALTER TABLE "{SCHEMA}".acts_embeddings ADD COLUMN embedding vector(1024);
                ELSIF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema='{SCHEMA}' AND table_name='acts_embeddings' AND column_name='embedding'
                ) THEN
                    ALTER TABLE "{SCHEMA}".acts_embeddings ADD COLUMN embedding vector(1024);
                END IF;
            END IF;
        END $$;
    """))

    # Indexes (idempotent)
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_document_records_matter_id ON "{SCHEMA}".document_records(matter_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_document_records_sha256 ON "{SCHEMA}".document_records(sha256)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_agent_runs_matter_id ON "{SCHEMA}".agent_runs(matter_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_agent_steps_run_id ON "{SCHEMA}".agent_steps(run_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_audit_events_matter_id ON "{SCHEMA}".audit_events(matter_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_legal_document_matter_id ON "{SCHEMA}".legal_document(matter_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS legal_document_search_tsv_idx ON "{SCHEMA}".legal_document USING gin(search_tsv)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS legal_document_body_trgm_idx ON "{SCHEMA}".legal_document USING gin(body gin_trgm_ops)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_legal_chunk_matter_id ON "{SCHEMA}".legal_chunk(matter_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_legal_chunk_document_id ON "{SCHEMA}".legal_chunk(document_id)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS legal_chunk_search_tsv_idx ON "{SCHEMA}".legal_chunk USING gin(search_tsv)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS legal_chunk_content_trgm_idx ON "{SCHEMA}".legal_chunk USING gin(content gin_trgm_ops)'))
    op.execute(sa.text(f'CREATE INDEX IF NOT EXISTS ix_acts_embeddings_source_id ON "{SCHEMA}".acts_embeddings(source_id)'))


def downgrade() -> None:
    # Non-destructive by policy: downgrade is a no-op for additive baseline.
    # Existing live data must not be dropped.
    pass
