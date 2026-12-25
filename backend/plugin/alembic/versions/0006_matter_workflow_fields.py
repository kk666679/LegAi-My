"""Matter workflow fields for LegAI M1

Revision ID: 0006_matter_workflow_fields
Revises: 0005_approvals_rbac
Create Date: 2026-12-23

Additive, idempotent. Adds matter workflow columns used by LegAI matter list/detail.
Backfills from existing meta when present. No Prisma/public DDL.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0006_matter_workflow_fields"
down_revision = "0005_approvals_rbac"
branch_labels = None
depends_on = None

SCHEMA = "legal_platform"
TABLE = "matters"


def _columns(insp, table: str, schema: str = SCHEMA) -> set[str]:
    try:
        return {c["name"] for c in insp.get_columns(table, schema=schema)}
    except Exception:
        return set()


def _indexes(insp, table: str, schema: str = SCHEMA) -> set[str]:
    try:
        return {i["name"] for i in insp.get_indexes(table, schema=schema) if i.get("name")}
    except Exception:
        return set()


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if not insp.has_table(TABLE, schema=SCHEMA):
        return

    cols = _columns(insp, TABLE)
    additions: list[tuple[str, sa.types.TypeEngine]] = [
        ("matter_number", sa.String(length=64)),
        ("matter_type", sa.String(length=64)),
        ("priority", sa.String(length=16)),
        ("court", sa.String(length=255)),
        ("case_number", sa.String(length=128)),
        ("assigned_to", sa.String(length=255)),
        ("deadline_at", sa.DateTime(timezone=True)),
        ("opened_at", sa.DateTime(timezone=True)),
        ("last_activity_at", sa.DateTime(timezone=True)),
    ]
    for name, col_type in additions:
        if name not in cols:
            op.add_column(TABLE, sa.Column(name, col_type, nullable=True), schema=SCHEMA)

    # Refresh inspector state after adds.
    insp = sa.inspect(bind)
    cols = _columns(insp, TABLE)
    idx = _indexes(insp, TABLE)

    index_specs = [
        ("ix_matters_matter_number", ["matter_number"]),
        ("ix_matters_matter_type", ["matter_type"]),
        ("ix_matters_priority", ["priority"]),
        ("ix_matters_case_number", ["case_number"]),
        ("ix_matters_assigned_to", ["assigned_to"]),
        ("ix_matters_deadline_at", ["deadline_at"]),
        ("ix_matters_last_activity_at", ["last_activity_at"]),
    ]
    for name, col_names in index_specs:
        if name not in idx and all(c in cols for c in col_names):
            op.create_index(name, TABLE, col_names, schema=SCHEMA)

    # Backfill only where target is null and meta has a value. Never invent business data.
    meta_map = {
        "matter_number": "matterNumber",
        "matter_type": "matterType",
        "priority": "priority",
        "court": "court",
        "case_number": "caseNumber",
        "assigned_to": "assignedTo",
    }
    for col, meta_key in meta_map.items():
        if col in cols:
            op.execute(
                sa.text(
                    f'''
                    UPDATE "{SCHEMA}"."{TABLE}"
                    SET "{col}" = NULLIF(meta ->> :meta_key, '')
                    WHERE "{col}" IS NULL AND meta ? :meta_key
                    '''
                ).bindparams(meta_key=meta_key)
            )

    if "opened_at" in cols:
        op.execute(
            sa.text(
                f'''
                UPDATE "{SCHEMA}"."{TABLE}"
                SET opened_at = created_at
                WHERE opened_at IS NULL
                '''
            )
        )
    if "last_activity_at" in cols:
        op.execute(
            sa.text(
                f'''
                UPDATE "{SCHEMA}"."{TABLE}"
                SET last_activity_at = COALESCE(updated_at, created_at)
                WHERE last_activity_at IS NULL
                '''
            )
        )
    if "matter_number" in cols:
        # Stable fallback for legacy rows; scoped uniqueness is a business rule to confirm.
        op.execute(
            sa.text(
                f'''
                UPDATE "{SCHEMA}"."{TABLE}"
                SET matter_number = 'M-' || upper(substr(replace(id::text, '-', ''), 1, 8))
                WHERE matter_number IS NULL
                '''
            )
        )


def downgrade() -> None:
    # Non-destructive by policy; columns may remain nullable.
    pass
