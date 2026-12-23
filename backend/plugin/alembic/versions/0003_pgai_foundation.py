"""pgai legal retrieval foundation + RLS + pgai destination governance

Revision ID: 0003_pgai_foundation
Revises: 0002_acts
Create Date: 2026-11-27
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_pgai_foundation"
down_revision = "0002_acts"
branch_labels = None
depends_on = None



# PRISMA_GUARD_NOOP: legacy migration targets pre-coexistence public schema.
# On live Prisma DB, do not apply destructive/conflicting public DDL.
def _is_prisma_live() -> bool:
    bind = op.get_bind()
    try:
        insp = sa.inspect(bind)
        return insp.has_table("_prisma_migrations", schema="public") or insp.has_table("organisations", schema="public")
    except Exception:
        return False

def upgrade() -> None:
    if _is_prisma_live():
        return
    # -------------------------------------------------------------------------
    # Extensions
    # -------------------------------------------------------------------------
    # vector/pg_trgm required for retrieval indexes; ai/vectorscale are optional in dev images.
    for ext in ["vector", "pg_trgm"]:
        op.execute(f"CREATE EXTENSION IF NOT EXISTS {ext} CASCADE;")
    for ext in ["ai", "vectorscale"]:
        op.execute(f"""
            DO $$
            BEGIN
                EXECUTE 'CREATE EXTENSION IF NOT EXISTS {ext} CASCADE';
            EXCEPTION WHEN OTHERS THEN
                RAISE NOTICE 'Optional extension % unavailable: %', '{ext}', SQLERRM;
            END $$;
        """)

    # -------------------------------------------------------------------------
    # Roles (least privilege; passwords must be set out-of-band in production)
    # -------------------------------------------------------------------------
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'legal_app') THEN
                CREATE ROLE legal_app LOGIN PASSWORD 'CHANGE_ME_APP' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'legal_vectorizer') THEN
                CREATE ROLE legal_vectorizer LOGIN PASSWORD 'CHANGE_ME_VECTORIZER' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'legal_rls_test') THEN
                CREATE ROLE legal_rls_test LOGIN PASSWORD 'CHANGE_ME_RLS_TEST' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS;
            END IF;
        END $$;
    """)

    # -------------------------------------------------------------------------
    # legal_document
    # -------------------------------------------------------------------------
    op.create_table(
        "legal_document",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column(
            "doc_type",
            sa.Text(),
            nullable=False,
            default="other",
        ),
        sa.Column("jurisdiction", sa.Text(), nullable=False),
        sa.Column(
            "legal_system",
            sa.Text(),
            nullable=False,
            default="common_law",
        ),
        sa.Column("language", sa.Text(), nullable=False, default="en"),
        sa.Column("court", sa.Text()),
        sa.Column("decision_date", sa.Date()),
        sa.Column("in_force", sa.Boolean(), nullable=False, default=True),
        sa.Column(
            "privilege",
            sa.Text(),
            nullable=False,
            default="public",
        ),
        sa.Column("source_id", sa.Text(), nullable=False, index=True),
        sa.Column("citation", sa.Text()),
        sa.Column("title", sa.Text()),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("search_tsv", postgresql.TSVECTOR(), sa.Computed("to_tsvector('simple', coalesce(title,'') || ' ' || coalesce(body,''))", persisted=True)),
    )
    op.execute("ALTER TABLE legal_document ADD CONSTRAINT legal_document_doc_type_chk CHECK (doc_type IN ('statute','judgment','contract','memo','regulation','filing','kb_section','other'))")
    op.execute("ALTER TABLE legal_document ADD CONSTRAINT legal_document_legal_system_chk CHECK (legal_system IN ('common_law','civil_law','mixed','religious','customary','other'))")
    op.execute("ALTER TABLE legal_document ADD CONSTRAINT legal_document_privilege_chk CHECK (privilege IN ('public','confidential','privileged','work_product'))")
    op.create_index("legal_document_matter_jurisdiction_idx", "legal_document", ["matter_id", "jurisdiction", "in_force", "privilege"])
    op.create_index("legal_document_language_idx", "legal_document", ["language"])
    op.create_index("legal_document_search_tsv_idx", "legal_document", ["search_tsv"], postgresql_using="gin")
    op.create_index("legal_document_body_trgm_idx", "legal_document", ["body"], postgresql_using="gin", postgresql_ops={"body": "gin_trgm_ops"})
    op.create_index("legal_document_meta_idx", "legal_document", ["meta"], postgresql_using="gin")
    op.create_unique_constraint("legal_document_matter_source_uniq", "legal_document", ["matter_id", "source_id"])

    # -------------------------------------------------------------------------
    # legal_chunk
    # -------------------------------------------------------------------------
    op.create_table(
        "legal_chunk",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("document_id", sa.BigInteger(), sa.ForeignKey("legal_document.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column("jurisdiction", sa.Text(), nullable=False),
        sa.Column("legal_system", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("in_force", sa.Boolean(), nullable=False, default=True),
        sa.Column("privilege", sa.Text(), nullable=False, default="public"),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("paragraph_ref", sa.Text()),
        sa.Column("page_ref", sa.Integer()),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", sa.Text(), nullable=True),  # Will be altered to vector(1024) below
        sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("search_tsv", postgresql.TSVECTOR(), sa.Computed("to_tsvector('simple', coalesce(content,''))", persisted=True)),
    )
    op.execute("ALTER TABLE legal_chunk ADD CONSTRAINT legal_chunk_privilege_chk CHECK (privilege IN ('public','confidential','privileged','work_product'))")
    op.create_unique_constraint("legal_chunk_document_chunk_uniq", "legal_chunk", ["document_id", "chunk_index"])
    op.create_index("legal_chunk_filter_idx", "legal_chunk", ["matter_id", "jurisdiction", "in_force", "privilege"])
    op.create_index("legal_chunk_language_idx", "legal_chunk", ["language"])
    op.create_index("legal_chunk_search_tsv_idx", "legal_chunk", ["search_tsv"], postgresql_using="gin")
    op.create_index("legal_chunk_content_trgm_idx", "legal_chunk", ["content"], postgresql_using="gin", postgresql_ops={"content": "gin_trgm_ops"})

    # Convert embedding column to vector(1024) if vector extension available
    op.execute("ALTER TABLE legal_chunk ALTER COLUMN embedding TYPE vector(1024) USING NULL;")

    # -------------------------------------------------------------------------
    # citation_edge
    # -------------------------------------------------------------------------
    op.create_table(
        "citation_edge",
        sa.Column("from_doc", sa.BigInteger(), sa.ForeignKey("legal_document.id", ondelete="CASCADE"), nullable=False),
        sa.Column("to_doc", sa.BigInteger(), sa.ForeignKey("legal_document.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relation", sa.Text(), nullable=False),
        sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False, default={}),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("from_doc", "to_doc", "relation", name="citation_edge_pkey"),
    )
    op.execute("ALTER TABLE citation_edge ADD CONSTRAINT citation_edge_relation_chk CHECK (relation IN ('cites','distinguishes','overrules','amends','follows','applies'))")
    op.execute("ALTER TABLE citation_edge ADD CONSTRAINT citation_edge_no_self CHECK (from_doc <> to_doc)")
    op.create_index("citation_edge_to_doc_idx", "citation_edge", ["to_doc"])
    op.create_index("citation_edge_relation_idx", "citation_edge", ["relation"])

    # -------------------------------------------------------------------------
    # Updated-at trigger
    # -------------------------------------------------------------------------
    op.execute("""
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$;
    """)
    op.execute("DROP TRIGGER IF EXISTS legal_document_set_updated_at ON legal_document;")
    op.execute("CREATE TRIGGER legal_document_set_updated_at BEFORE UPDATE ON legal_document FOR EACH ROW EXECUTE FUNCTION set_updated_at();")
    op.execute("DROP TRIGGER IF EXISTS legal_chunk_set_updated_at ON legal_chunk;")
    op.execute("CREATE TRIGGER legal_chunk_set_updated_at BEFORE UPDATE ON legal_chunk FOR EACH ROW EXECUTE FUNCTION set_updated_at();")

    # -------------------------------------------------------------------------
    # RLS: fail closed when app.matter_id is missing/invalid
    # -------------------------------------------------------------------------
    op.execute("ALTER TABLE legal_document ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE legal_document FORCE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE legal_chunk ENABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE legal_chunk FORCE ROW LEVEL SECURITY;")

    op.execute("""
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
    """)

    op.execute("""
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
    """)

    op.execute("""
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
    """)

    op.execute("""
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
    """)

    # -------------------------------------------------------------------------
    # Grants (least privilege)
    # -------------------------------------------------------------------------
    op.execute("GRANT USAGE ON SCHEMA public TO legal_app, legal_vectorizer, legal_rls_test;")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON legal_document, legal_chunk, citation_edge TO legal_app;")
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legal_app;")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON legal_document, legal_chunk, citation_edge TO legal_vectorizer;")
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legal_vectorizer;")
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'ai') THEN
                EXECUTE 'GRANT USAGE ON SCHEMA ai TO legal_vectorizer';
                EXECUTE 'GRANT SELECT ON ALL TABLES IN SCHEMA ai TO legal_vectorizer';
            END IF;
        END $$;
    """)
    op.execute("GRANT SELECT ON legal_document, legal_chunk, citation_edge TO legal_rls_test;")
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legal_rls_test;")

    # -------------------------------------------------------------------------
    # Fix acts_embeddings.embedding to vector(1024)
    # -------------------------------------------------------------------------
    op.execute("ALTER TABLE acts_embeddings ALTER COLUMN embedding TYPE vector(1024) USING embedding::vector(1024);")

    # -------------------------------------------------------------------------
    # Audit immutability: append-only enforcement via trigger
    # -------------------------------------------------------------------------
    op.execute("""
        CREATE OR REPLACE FUNCTION audit_immutable_guard()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'UPDATE' THEN
                RAISE EXCEPTION 'audit_events is append-only: UPDATE not permitted';
            ELSIF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION 'audit_events is append-only: DELETE not permitted';
            END IF;
            RETURN NEW;
        END;
        $$;
    """)
    op.execute("DROP TRIGGER IF EXISTS audit_events_immutable ON audit_events;")
    op.execute("CREATE TRIGGER audit_events_immutable BEFORE UPDATE OR DELETE ON audit_events FOR EACH ROW EXECUTE FUNCTION audit_immutable_guard();")

    # Revoke UPDATE/DELETE on audit_events from application roles
    op.execute("REVOKE UPDATE, DELETE ON audit_events FROM legal_app, legal_vectorizer, legal_rls_test;")


def downgrade() -> None:
    if _is_prisma_live():
        return
    # Audit immutability
    op.execute("DROP TRIGGER IF EXISTS audit_events_immutable ON audit_events;")
    op.execute("DROP FUNCTION IF EXISTS audit_immutable_guard();")

    # Grants (best effort)
    op.execute("REVOKE ALL ON legal_document, legal_chunk, citation_edge FROM legal_app, legal_vectorizer, legal_rls_test;")
    op.execute("REVOKE USAGE ON SCHEMA public FROM legal_app, legal_vectorizer, legal_rls_test;")
    op.execute("REVOKE USAGE ON SCHEMA ai FROM legal_vectorizer;")

    # RLS
    op.execute("DROP POLICY IF EXISTS legal_document_matter_select ON legal_document;")
    op.execute("DROP POLICY IF EXISTS legal_document_matter_write ON legal_document;")
    op.execute("DROP POLICY IF EXISTS legal_chunk_matter_select ON legal_chunk;")
    op.execute("DROP POLICY IF EXISTS legal_chunk_matter_write ON legal_chunk;")
    op.execute("ALTER TABLE legal_document DISABLE ROW LEVEL SECURITY;")
    op.execute("ALTER TABLE legal_chunk DISABLE ROW LEVEL SECURITY;")

    # Tables
    op.drop_table("citation_edge")
    op.drop_table("legal_chunk")
    op.drop_table("legal_document")

    # Roles
    op.execute("DROP ROLE IF EXISTS legal_rls_test;")
    op.execute("DROP ROLE IF EXISTS legal_vectorizer;")
    op.execute("DROP ROLE IF EXISTS legal_app;")

    # Extensions (keep - other schemas may depend)
    # for ext in ["vectorscale", "ai", "pg_trgm", "vector"]:
    #     op.execute(f"DROP EXTENSION IF EXISTS {ext} CASCADE;")

    # acts_embeddings embedding revert (best effort)
    op.execute("ALTER TABLE acts_embeddings ALTER COLUMN embedding TYPE TEXT USING embedding::TEXT;")