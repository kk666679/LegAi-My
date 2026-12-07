#!/usr/bin/env python3
"""Validate PostgreSQL + pgai foundation.

Checks extensions, key tables, RLS flags/policies. Optional RLS smoke runs only
when roles/tables required by the foundation are present.

Usage:
  python scripts/validate_pg_foundation.py --dsn postgresql://postgres:postgres@localhost:5432/postgres
"""

from __future__ import annotations

import argparse
import asyncio

try:
    import asyncpg
except ImportError:
    print("asyncpg not installed. Run: pip install asyncpg")
    raise SystemExit(1) from None


async def table_exists(conn: asyncpg.Connection, name: str, schema: str = "legal_platform") -> bool:
    reg = name if "." in name else f"{schema}.{name}"
    return bool(await conn.fetchval("SELECT to_regclass($1) IS NOT NULL", reg))


async def role_exists(conn: asyncpg.Connection, name: str) -> bool:
    return bool(await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname=$1", name))


def _qual(name: str, schema: str) -> tuple[str, str, str]:
    if "." in name:
        s, t = name.split(".", 1)
        return s, t, f'{s}.{t}'
    return schema, name, f'"{schema}".{name}'


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dsn", default="postgresql://postgres:postgres@localhost:5432/postgres")
    parser.add_argument("--schema", default="legal_platform")
    parser.add_argument(
        "--strict-rls", action="store_true",
        help="Fail when RLS/policies missing on legal_document/legal_chunk",
    )
    args = parser.parse_args()

    conn = await asyncpg.connect(args.dsn)
    ok = True
    try:
        print("=== Extensions ===")
        for ext in ["vector", "pg_trgm", "ai", "vectorscale"]:
            row = await conn.fetchrow(
                "SELECT extname, extversion FROM pg_extension WHERE extname=$1", ext
            )
            required = ext in {"vector", "pg_trgm"}
            if row:
                print(f"OK {row['extname']} {row['extversion']}")
            else:
                print(f"{'MISSING' if required else 'OPTIONAL-MISSING'} {ext}")
                if required:
                    ok = False

        print("\n=== Tables ===")
        for tbl in [
            "legal_document", "legal_chunk", "citation_edge", "acts", "acts_embeddings",
            "matters", "agent_runs", "agent_steps", "audit_events",
        ]:
            exists = await table_exists(conn, tbl, args.schema)
            required = tbl in {"legal_document", "legal_chunk", "citation_edge"}
            status = "OK" if exists else ("MISSING" if required else "OPTIONAL-MISSING")
            print(f"{status} {args.schema}.{tbl}")
            if required and not exists:
                ok = False

        print("\n=== RLS ===")
        for tbl in ["legal_document", "legal_chunk"]:
            s, t, q = _qual(tbl, args.schema)
            if not await table_exists(conn, tbl, args.schema):
                continue
            rls = await conn.fetchrow(
                "SELECT c.relrowsecurity, c.relforcerowsecurity FROM pg_class c "
                "JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=$1 AND c.relname=$2",
                s, t,
            )
            rls_on = bool(rls and rls["relrowsecurity"])
            rls_force = bool(rls and rls["relforcerowsecurity"])
            enabled = rls_on and rls_force
            status = "OK" if enabled else "WARN"
            print(f"{status} {q} rls={rls_on} force={rls_force}")
            if not enabled and args.strict_rls:
                ok = False
            policies = await conn.fetch(
                "SELECT policyname, cmd FROM pg_policies WHERE schemaname=$1 AND tablename=$2 "
                "ORDER BY policyname",
                s, t,
            )
            for p in policies:
                print(f"  policy {p['policyname']} ({p['cmd']})")

        print("\n=== RLS smoke (optional) ===")
        has_doc = await table_exists(conn, "legal_document", args.schema)
        has_role = await role_exists(conn, "legal_rls_test")
        if has_doc and has_role:
            try:
                async with conn.transaction():
                    await conn.execute("SET LOCAL ROLE legal_rls_test")
                    await conn.execute("RESET app.matter_id")
                    count = await conn.fetchval(
                        f'SELECT count(*) FROM "{args.schema}".legal_document'
                    )
                    print(
                        f"no-matter visible rows: {count} "
                        "(public-only expected by current policy)"
                    )
            except Exception as e:
                print(f"RLS smoke skipped: {e}")
        else:
            print("Skipped: legal_document or legal_rls_test role missing")

        print("\n=== Data sanity (non-destructive) ===")
        for tbl in [
            "legal_document",
            "legal_chunk",
            "organizations",
            "matters",
            "agent_runs",
            "audit_events",
        ]:
            if await table_exists(conn, tbl, args.schema):
                n = await conn.fetchval(f'SELECT count(*) FROM "{args.schema}".{tbl}')
                print(f"OK {args.schema}.{tbl} rows={n}")
        print(f"\nRESULT={'PASS' if ok else 'FAIL'}")
        return 0 if ok else 1
    finally:
        await conn.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
