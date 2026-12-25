#!/usr/bin/env python3
"""Setup and validate local PostgreSQL + pgai foundation.

Usage:
    python scripts/setup_local_pg.py
    python scripts/setup_local_pg.py --validate-only
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path


def has_cmd(name: str) -> bool:
    return shutil.which(name) is not None


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd))
    return subprocess.run(cmd, check=True, **kwargs)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate-only", action="store_true")
    parser.add_argument("--dsn", default="postgresql://postgres:postgres@localhost:5432/postgres")
    args = parser.parse_args()

    docker_ok = has_cmd("docker")
    psql_ok = has_cmd("psql")
    print(f"Docker: {'yes' if docker_ok else 'no'}")
    print(f"psql:   {'yes' if psql_ok else 'no'}")

    if args.validate_only:
        return subprocess.run(
            [sys.executable, "scripts/validate_pg_foundation.py", "--dsn", args.dsn],
            check=False,
        ).returncode

    if not docker_ok:
        print("Docker unavailable. Manual Phase 1 path:")
        print("  1) Start PostgreSQL 17 + pgai/pgvector/pgvectorscale")
        print("  2) psql -f db/migrations/001_phase1_foundation.sql")
        print("  3) alembic upgrade head")
        print(
            "  4) psql -f db/tests/rls_smoke.sql "
            "(as non-owner/non-BYPASSRLS context where applicable)"
        )
        print("  5) python scripts/validate_pg_foundation.py --dsn <dsn>")
        return 2

    root = Path(__file__).resolve().parents[1]
    foundation = root / "db" / "migrations" / "001_phase1_foundation.sql"
    smoke = root / "db" / "tests" / "rls_smoke.sql"

    run(["docker", "compose", "up", "-d", "db", "redis", "ollama"])
    time.sleep(10)

    with foundation.open("rb") as f:
        run(
            ["docker", "compose", "exec", "-T", "db", "psql", "-U", "postgres",
             "-d", "postgres", "-v", "ON_ERROR_STOP=1"],
            stdin=f,
        )
    run([sys.executable, "-m", "alembic", "upgrade", "head"])
    with smoke.open("rb") as f:
        run(
            ["docker", "compose", "exec", "-T", "db", "psql", "-U", "postgres",
             "-d", "postgres", "-v", "ON_ERROR_STOP=1"],
            stdin=f,
        )
    return subprocess.run(
            [sys.executable, "scripts/validate_pg_foundation.py", "--dsn", args.dsn],
            check=False,
        ).returncode


if __name__ == "__main__":
    raise SystemExit(main())

