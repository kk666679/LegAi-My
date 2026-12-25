"""Human approvals and RBAC tables

Revision ID: 0005_approvals_rbac
Revises: 0004_rbac
Create Date: 2026-11-28

Additive approval table in legal_platform schema; idempotent; no Prisma public DDL.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_approvals_rbac"
down_revision = "0005_legal_platform_baseline"
branch_labels = None
depends_on = None


SCHEMA = "legal_platform"


# PRISMA_GUARD_NOOP
def _is_prisma_live() -> bool:
    bind = op.get_bind()
    try:
        insp = sa.inspect(bind)
        return insp.has_table("_prisma_migrations", schema="public") or insp.has_table("organisations", schema="public")
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    op.execute(sa.text(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}"'))
    if insp.has_table("human_approvals", schema=SCHEMA):
        return
    op.create_table(
        "human_approvals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=sa.text("gen_random_uuid()")),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("legal_platform.agent_runs.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("matter_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("legal_platform.matters.id"), nullable=False, index=True),
        sa.Column("action", sa.String(128), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("requested_by", sa.String(255)),
        sa.Column("reviewer_id", sa.String(255)),
        sa.Column("reviewed_at", sa.DateTime(timezone=True)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        schema=SCHEMA,
    )
    op.create_index("ix_human_approvals_status", "human_approvals", ["status"], schema=SCHEMA)
    op.create_index("ix_human_approvals_matter", "human_approvals", ["matter_id", "status"], schema=SCHEMA)


def downgrade() -> None:
    # non-destructive by policy
    pass
