from __future__ import annotations

from app.core.alembic_guards import PRISMA_PUBLIC_TABLES, is_prisma_public_table


def test_prisma_public_tables_are_protected():
    assert "users" in PRISMA_PUBLIC_TABLES
    assert "organisations" in PRISMA_PUBLIC_TABLES
    assert "_prisma_migrations" in PRISMA_PUBLIC_TABLES
    assert is_prisma_public_table("users", "public")
    assert is_prisma_public_table("matters", "public")
    assert not is_prisma_public_table("legal_document", "legal_platform")
    assert not is_prisma_public_table("agent_runs", "legal_platform")
