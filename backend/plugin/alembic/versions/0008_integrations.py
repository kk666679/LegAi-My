"""Real integration platform tables

Revision ID: 0008_integrations
Revises: 0007_legal_provenance
Create Date: 2026-12-23

Additive/idempotent. Stores organization integration config, encrypted credentials,
permissions, external account mappings, sync jobs/logs, and audit logs.
No secrets stored in plaintext. No Prisma/public tables touched.
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0008_integrations"
down_revision = "0007_legal_provenance"
branch_labels = None
depends_on = None

SCHEMA = "legal_platform"


def _has_table(insp, name: str) -> bool:
    try:
        return insp.has_table(name, schema=SCHEMA)
    except Exception:
        return False


def _has_index(insp, table: str, name: str) -> bool:
    try:
        return any(i.get("name") == name for i in insp.get_indexes(table, schema=SCHEMA))
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    if not _has_table(insp, "integration_providers"):
        op.create_table(
            "integration_providers",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("provider", sa.String(length=64), nullable=False),
            sa.Column("kind", sa.String(length=32), nullable=False),
            sa.Column("display_name", sa.String(length=255), nullable=False),
            sa.Column("capabilities", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("default_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.UniqueConstraint("provider", name="uq_integration_providers_provider"),
            schema=SCHEMA,
        )
        op.create_index("ix_integration_providers_provider", "integration_providers", ["provider"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "organization_integrations"):
        op.create_table(
            "organization_integrations",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("provider", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="disconnected"),
            sa.Column("display_name", sa.String(length=255), nullable=True),
            sa.Column("config", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("granted_scopes", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
            sa.Column("last_connected_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("created_by", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["organization_id"], [f"{SCHEMA}.organizations.id"], ondelete="CASCADE"),
            sa.UniqueConstraint("organization_id", "provider", name="uq_org_integration_provider"),
            schema=SCHEMA,
        )
        op.create_index("ix_org_integrations_org", "organization_integrations", ["organization_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_org_integrations_provider", "organization_integrations", ["provider"], unique=False, schema=SCHEMA)
        op.create_index("ix_org_integrations_status", "organization_integrations", ["status"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "integration_credentials"):
        op.create_table(
            "integration_credentials",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("integration_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("credential_type", sa.String(length=32), nullable=False),
            sa.Column("encrypted_payload", sa.Text(), nullable=False),
            sa.Column("key_id", sa.String(length=128), nullable=True),
            sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("refresh_lock_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["integration_id"], [f"{SCHEMA}.organization_integrations.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
        op.create_index("ix_integration_credentials_integration", "integration_credentials", ["integration_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_credentials_expires", "integration_credentials", ["token_expires_at"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "integration_permissions"):
        op.create_table(
            "integration_permissions",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("integration_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("scope", sa.String(length=512), nullable=False),
            sa.Column("granted", sa.Boolean(), nullable=False, server_default=sa.text("true")),
            sa.Column("granted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["integration_id"], [f"{SCHEMA}.organization_integrations.id"], ondelete="CASCADE"),
            sa.UniqueConstraint("integration_id", "scope", name="uq_integration_scope"),
            schema=SCHEMA,
        )
        op.create_index("ix_integration_permissions_integration", "integration_permissions", ["integration_id"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "external_account_mappings"):
        op.create_table(
            "external_account_mappings",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("integration_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("external_account_id", sa.String(length=255), nullable=False),
            sa.Column("external_email", sa.String(length=320), nullable=True),
            sa.Column("external_name", sa.String(length=255), nullable=True),
            sa.Column("profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.text("false")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["integration_id"], [f"{SCHEMA}.organization_integrations.id"], ondelete="CASCADE"),
            sa.UniqueConstraint("integration_id", "external_account_id", name="uq_integration_external_account"),
            schema=SCHEMA,
        )
        op.create_index("ix_external_account_mappings_integration", "external_account_mappings", ["integration_id"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "integration_sync_jobs"):
        op.create_table(
            "integration_sync_jobs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("integration_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("job_type", sa.String(length=64), nullable=False, server_default="manual_sync"),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="queued"),
            sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("result", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("idempotency_key", sa.String(length=255), nullable=True),
            sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_by", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["integration_id"], [f"{SCHEMA}.organization_integrations.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
        op.create_index("ix_integration_sync_jobs_integration", "integration_sync_jobs", ["integration_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_sync_jobs_status", "integration_sync_jobs", ["status"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_sync_jobs_idempotency", "integration_sync_jobs", ["idempotency_key"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "integration_sync_logs"):
        op.create_table(
            "integration_sync_logs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
            sa.Column("level", sa.String(length=16), nullable=False, server_default="info"),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            sa.ForeignKeyConstraint(["job_id"], [f"{SCHEMA}.integration_sync_jobs.id"], ondelete="CASCADE"),
            schema=SCHEMA,
        )
        op.create_index("ix_integration_sync_logs_job", "integration_sync_logs", ["job_id"], unique=False, schema=SCHEMA)

    insp = sa.inspect(bind)
    if not _has_table(insp, "integration_audit_logs"):
        op.create_table(
            "integration_audit_logs",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
            sa.Column("organization_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("integration_id", postgresql.UUID(as_uuid=True), nullable=True),
            sa.Column("provider", sa.String(length=64), nullable=False),
            sa.Column("action", sa.String(length=128), nullable=False),
            sa.Column("actor_id", sa.String(length=255), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="ok"),
            sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
            schema=SCHEMA,
        )
        op.create_index("ix_integration_audit_logs_org", "integration_audit_logs", ["organization_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_audit_logs_integration", "integration_audit_logs", ["integration_id"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_audit_logs_provider", "integration_audit_logs", ["provider"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_audit_logs_action", "integration_audit_logs", ["action"], unique=False, schema=SCHEMA)
        op.create_index("ix_integration_audit_logs_actor", "integration_audit_logs", ["actor_id"], unique=False, schema=SCHEMA)


def downgrade() -> None:
    # Non-destructive by policy.
    pass
