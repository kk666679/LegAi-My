"""acts table for Malaysian Acts corpus

Revision ID: 0002_acts
Revises: 0001_core_platform
Create Date: 2026-11-27 10:00:00
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_acts"
down_revision = "0001_core_platform"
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
    op.create_table(
        "acts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("act_number", sa.Integer(), nullable=False, unique=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("pdf_url", sa.String(), nullable=True),
        sa.Column("full_text", sa.Text(), nullable=False),
        sa.Column("fetched_at", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_acts_act_number", "acts", ["act_number"])

    # Embeddings table for pgai/manual fallback; Phase 2 should align this with
    # pgai vectorizer destination naming and configured dimension (bge-m3: 1024).
    op.create_table(
        "acts_embeddings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("source_id", sa.Integer(), sa.ForeignKey("acts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk", sa.Text(), nullable=False),
        sa.Column("embedding", sa.Text(), nullable=True),  # target: vector(1024) in pgai/pgvector
    )

    op.create_index("ix_acts_embeddings_source_id", "acts_embeddings", ["source_id"])


def downgrade() -> None:
    if _is_prisma_live():
        return
    op.drop_table("acts_embeddings")
    op.drop_table("acts")
