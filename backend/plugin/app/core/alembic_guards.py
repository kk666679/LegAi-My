from __future__ import annotations

"""Alembic safety guards for live Prisma coexistence.

Non-negotiable: never drop/rename/truncate/alter Prisma-owned public tables.
"""

from dataclasses import dataclass  # noqa: E402

from sqlalchemy import text  # noqa: E402
from sqlalchemy.engine import Connection  # noqa: E402

PRISMA_PUBLIC_TABLES = {
    "_prisma_migrations",
    "agent_actions",
    "ai_governance_logs",
    "alerts",
    "audit_logs",
    "citation_references",
    "clients",
    "contracts",
    "country_configs",
    "credit_accounts",
    "credit_transactions",
    "debate_transcripts",
    "devices",
    "draft_analyses",
    "draft_documents",
    "draft_jobs",
    "evidence_references",
    "index_stats",
    "invoice_items",
    "invoices",
    "key_audit_logs",
    "legal_documents",
    "matter_events",
    "matters",
    "model_routing_configs",
    "organisations",
    "pairing_requests",
    "payment_audit_logs",
    "payment_customers",
    "payment_provider_accounts",
    "payment_records",
    "payment_refunds",
    "payment_routing_rules",
    "payment_webhook_events",
    "plan_prices",
    "promotions",
    "provider_configs",
    "risk_scores",
    "sessions",
    "subscriptions",
    "tax_rules",
    "user_consents",
    "users",
    "vector_docs",
}

APP_SCHEMA = "legal_platform"


@dataclass(frozen=True)
class GuardConfig:
    app_schema: str = APP_SCHEMA
    prisma_tables: frozenset[str] = frozenset(PRISMA_PUBLIC_TABLES)


def ensure_app_schema(conn: Connection, schema: str = APP_SCHEMA) -> None:
    conn.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))


def is_prisma_public_table(table_name: str, schema: str | None, cfg: GuardConfig = GuardConfig()) -> bool:
    return (schema or "public") == "public" and table_name in cfg.prisma_tables


def assert_not_prisma_public(table_name: str, schema: str | None, op_name: str, cfg: GuardConfig = GuardConfig()) -> None:
    if is_prisma_public_table(table_name, schema, cfg):
        raise RuntimeError(
            f"Blocked destructive/unsafe migration op '{op_name}' on Prisma-owned public table '{table_name}'. "
            "App migrations must target legal_platform only."
        )
