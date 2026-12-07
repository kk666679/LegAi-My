from __future__ import annotations

import os
import re
from pathlib import Path

import psycopg

AI_SQL_CANDIDATES = [
    Path("pgai/projects/pgai/pgai/data/ai.sql"),
    Path("pgai/projects/pgai/src/pgai/data/ai.sql"),
]


def load_env(path: Path = Path(".env.local")) -> dict[str, str]:
    env: dict[str, str] = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)\s*$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            v = v[1:-1]
        env[k] = v
    return env


def get_db_url(cli_url: str | None) -> str:
    if cli_url:
        return cli_url
    env = load_env()
    return (
        os.getenv("PGAI_DB_URL")
        or os.getenv("ORM_POSTGRES_URL")
        or os.getenv("ORM_PRISMA_DATABASE_URL")
        or os.getenv("DATABASE_URL_SYNC")
        or env.get("PGAI_DB_URL")
        or env.get("ORM_POSTGRES_URL")
        or env.get("ORM_PRISMA_DATABASE_URL")
        or env.get("DATABASE_URL_SYNC")
        or ""
    )


def find_ai_sql() -> Path:
    for candidate in AI_SQL_CANDIDATES:
        if candidate.exists():
            return candidate
    # Search broadly
    for p in Path(".").rglob("ai.sql"):
        if "pgai" in str(p).lower():
            return p
    raise RuntimeError("Could not locate pgai ai.sql data file")


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Install pgai library into PostgreSQL (real install).")
    parser.add_argument("--db-url", default=None)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    url = get_db_url(args.db_url)
    if not url:
        raise SystemExit("No DB URL. Set PGAI_DB_URL/ORM_POSTGRES_URL or pass --db-url.")

    ai_sql_path = find_ai_sql()
    ai_sql_template = ai_sql_path.read_text(encoding="utf-8")

    with psycopg.connect(url, autocommit=True, connect_timeout=30) as conn:
        with conn.cursor() as cur:
            # Server version check
            cur.execute("select current_setting('server_version_num', true)::int / 10000")
            result = cur.fetchone()
            pg_version = int(result[0]) if result is not None else None
            if pg_version and pg_version < 15:
                raise SystemExit(f"postgres {pg_version} unsupported; pgai requires >=15")

            # Ensure vector extension exists
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")

            # Determine vector extension schema
            cur.execute(
                """
                select n.nspname
                from pg_extension e
                join pg_namespace n on n.oid = e.extnamespace
                where e.extname = 'vector'
                """
            )
            result = cur.fetchone()
            if result is None or result[0] is None:
                raise SystemExit("vector extension not installed")
            vector_schema = result[0]

            sql = ai_sql_template.replace("@extschema:vector@", vector_schema)
            sql = sql.replace("__version__", "0.12.1")

            # Conditionally create ai extension if GUC vectorizer url is set
            cur.execute("select pg_catalog.current_setting('ai.external_functions_executor_url', true) as val")
            result = cur.fetchone()
            if result is not None and result[0] is not None:
                conn.execute("CREATE EXTENSION IF NOT EXISTS ai cascade")

            # Check ai extension version if present
            cur.execute("select extversion from pg_extension where extname = 'ai'")
            result = cur.fetchone()
            if result is not None and result[0] is not None:
                print(f"ai extension present: {result[0]}")

            try:
                conn.execute(sql)  # type: ignore[arg-type]
                print("pgai library installed successfully.")
            except psycopg.errors.DuplicateObject as exc:
                msg = getattr(exc.diag, "message_primary", "") or ""
                if (not args.strict) and ("pgai library has already been installed" in msg):
                    print("pgai library already installed; skipping.")
                else:
                    raise

    return 0


if __name__ == "__main__":
    raise SystemExit(main())