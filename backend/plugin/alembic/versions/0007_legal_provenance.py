"""Legal provenance / citation-audit persistence for M1.1

Revision ID: 0007_legal_provenance
Revises: 0006_matter_workflow_fields
Create Date: 2026-12-23

Additive. Stores time-aware legal record provenance, chunk provenance, and citation-gate audit.
Does not claim content verified; verification fields default to unverified/metadata_only.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0007_legal_provenance"
down_revision = "0006_matter_workflow_fields"
branch_labels = None
depends_on = None

SCHEMA = "legal_platform"


def _has_table(insp, name: str) -> bool:
    try:
        return insp.has_table(name, schema=SCHEMA)
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if not _has_table(insp, "legal_record_provenance"):
        op.create_table(
            "legal_record_provenance",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("record_key", sa.String(length=128), nullable=False),
            sa.Column("act_no", sa.BigInteger(), nullable=True),
            sa.Column("title_en", sa.Text(), nullable=True),
            sa.Column("title_ms", sa.Text(), nullable=True),
            sa.Column("jurisdiction", sa.String(length=32), nullable=False, server_default="Malaysia"),
            sa.Column("source", sa.String(length=64), nullable=False, server_default="LOM_AGC"),
            sa.Column("source_url", sa.Text(), nullable=True),
            sa.Column("royal_assent_at", sa.String(length=32), nullable=True),
            sa.Column("published_at", sa.String(length=32), nullable=True),
            sa.Column("commenced_at", sa.String(length=32), nullable=True),
            sa.Column("effective_status", sa.String(length=32), nullable=False, server_default="status_unverified"),
            sa.Column("amendment_history", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
            sa.Column("revision_version", sa.String(length=128), nullable=True),
            sa.Column("commencement_remark", sa.Text(), nullable=True),
            sa.Column("territorial_scope", sa.Text(), nullable=True),
            sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("source_snapshot_id", sa.String(length=128), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("verified_by", sa.String(length=255), nullable=True),
            sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("embedding_model", sa.String(length=255), nullable=True),
            sa.Column("content_hash", sa.String(length=128), nullable=True),
            sa.Column("source_verified", sa.String(length=32), nullable=False, server_default="unverified"),
            sa.Column("content_verified", sa.String(length=32), nullable=False, server_default="metadata_only"),
            sa.Column("status_verified", sa.String(length=32), nullable=False, server_default="unverified"),
            sa.Column("verification_required", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("verification_evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
            sa.Column("domains", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
            sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )
        op.create_index("ix_legal_record_provenance_record_key", "legal_record_provenance", ["record_key"], unique=True, schema=SCHEMA)
        op.create_index("ix_legal_record_provenance_act_no", "legal_record_provenance", ["act_no"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_record_provenance_snapshot", "legal_record_provenance", ["source_snapshot_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_record_provenance_content_hash", "legal_record_provenance", ["content_hash"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "legal_chunk_provenance"):
        op.create_table(
            "legal_chunk_provenance",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("chunk_key", sa.String(length=255), nullable=False),
            sa.Column("record_key", sa.String(length=128), nullable=False),
            sa.Column("act_no", sa.BigInteger(), nullable=True),
            sa.Column("section", sa.String(length=128), nullable=True),
            sa.Column("subsection", sa.String(length=128), nullable=True),
            sa.Column("revision_version", sa.String(length=128), nullable=True),
            sa.Column("source_timeline", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("source_snapshot_id", sa.String(length=128), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("verified_by", sa.String(length=255), nullable=True),
            sa.Column("indexed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("embedding_model", sa.String(length=255), nullable=True),
            sa.Column("content_hash", sa.String(length=128), nullable=True),
            sa.Column("content_verified", sa.String(length=32), nullable=False, server_default="unverified"),
            sa.Column("language", sa.String(length=16), nullable=False, server_default="unknown"),
            sa.Column("text", sa.Text(), nullable=True),
            sa.Column("meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["record_key"], [f"{SCHEMA}.legal_record_provenance.record_key"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
        op.create_index("ix_legal_chunk_provenance_chunk_key", "legal_chunk_provenance", ["chunk_key"], unique=True, schema=SCHEMA)
        op.create_index("ix_legal_chunk_provenance_record_key", "legal_chunk_provenance", ["record_key"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_chunk_provenance_act_no", "legal_chunk_provenance", ["act_no"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_chunk_provenance_snapshot", "legal_chunk_provenance", ["source_snapshot_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_chunk_provenance_content_hash", "legal_chunk_provenance", ["content_hash"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "legal_citation_audit"):
        op.create_table(
            "legal_citation_audit",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("citation_id", sa.String(length=255), nullable=False),
            sa.Column("record_key", sa.String(length=128), nullable=True),
            sa.Column("act_no", sa.BigInteger(), nullable=True),
            sa.Column("provision", sa.String(length=255), nullable=True),
            sa.Column("requested_date", sa.String(length=64), nullable=True),
            sa.Column("citation_allowed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("reasons", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
            sa.Column("effective_status", sa.String(length=32), nullable=True),
            sa.Column("source_timeline", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("system_timeline", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("verification", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("actor", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )
        op.create_index("ix_legal_citation_audit_citation_id", "legal_citation_audit", ["citation_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_citation_audit_record_key", "legal_citation_audit", ["record_key"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_citation_audit_act_no", "legal_citation_audit", ["act_no"], unique=False, schema=SCHEMA)
        op.create_index("ix_legal_citation_audit_record_created", "legal_citation_audit", ["record_key", "created_at"], unique=False, schema=SCHEMA)


def downgrade() -> None:
    # Non-destructive by policy.
    pass
