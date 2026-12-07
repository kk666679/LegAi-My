from __future__ import annotations

# pgai end-to-end readiness check.
# Read-only by default. Use --mutating to exercise a real vectorizer in an isolated scratch schema.
import argparse
import asyncio
import json
import os
import re
import signal
import uuid
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

env = {}
for f in [".env", ".env.local"]:
    p = Path(f)
    if p.exists():
        env.update({k: v for k, v in dotenv_values(f).items() if v})

db_url = os.getenv("DATABASE_URL") or os.getenv("PGAI_DATABASE_URL") or env.get("DATABASE_URL")
ollama_host = (os.getenv("OLLAMA_HOST") or env.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")

def _raise_system_exit(signum, frame):
    raise SystemExit(128 + signum)



signal.signal(signal.SIGTERM, _raise_system_exit)
signal.signal(signal.SIGINT, _raise_system_exit)


def make_engine(url):
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    url = url.replace("sslmode=require", "ssl=require")
    return create_async_engine(url)


async def read_only_report():
    report = {"database_url_set": bool(db_url), "ollama_host": ollama_host}
    if not db_url:
        report["error"] = "DATABASE_URL not set"
        print(json.dumps(report, indent=2))
        return 1
    eng = make_engine(db_url)
    try:
        async with eng.connect() as c:
            exts = (await c.execute(text("SELECT extname, extversion FROM pg_extension ORDER BY extname"))).all()
            report["extensions"] = [{"name": e[0], "version": e[1]} for e in exts]
            report["has_ai"] = any(e[0] == "ai" for e in exts)
            report["has_vector"] = any(e[0] == "vector" for e in exts)
            report["has_vectorscale"] = any(e[0] == "vectorscale" for e in exts)
            report["has_pg_trgm"] = any(e[0] == "pg_trgm" for e in exts)
            lp_tables = (await c.execute(text(
                "SELECT count(*) FROM information_schema.tables WHERE table_schema='legal_platform'"
            ))).scalar()
            report["legal_platform_tables"] = lp_tables
            if lp_tables and lp_tables > 0:
                report["legal_document"] = (await c.execute(text("SELECT count(*) FROM legal_platform.legal_document"))).scalar()
                report["legal_chunk"] = (await c.execute(text("SELECT count(*) FROM legal_platform.legal_chunk"))).scalar()
                report["chunks_with_embedding"] = (await c.execute(text("SELECT count(*) FROM legal_platform.legal_chunk WHERE embedding IS NOT NULL"))).scalar()
            rls = (await c.execute(text(
                "SELECT relname, relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname IN ('legal_document','legal_chunk') AND relnamespace=(SELECT oid FROM pg_namespace WHERE nspname='legal_platform')"
            ))).all()
            report["rls"] = [{"table": r[0], "enabled": r[1], "forced": r[2]} for r in rls]
    except Exception as exc:
        report["error"] = str(exc)[:500]
    finally:
        await eng.dispose()
    print(json.dumps(report, indent=2))
    if report.get("error"):
        return 1
    if not report.get("has_ai"):
        print("\nBLOCKED: pgai 'ai' extension not available on this database.")
        return 2
    if report.get("chunks_with_embedding", 0) == 0:
        print("\nBLOCKED: no embeddings populated. Run Ollama + vectorizer backfill.")
        return 3
    print("\npgai E2E prerequisites met.")
    return 0



async def _wait_for_ollama(host, retries=30, delay=2.0):
    import httpx

    async with httpx.AsyncClient(timeout=10.0) as client:
        for attempt in range(1, retries + 1):
            try:
                r = await client.get(f"{host}/api/tags")
                if r.status_code < 500:
                    # Verify embedding endpoint accepts a tiny request
                    er = await client.post(f"{host}/api/embed", json={"model": "bge-m3", "input": "healthcheck"})
                    if er.status_code < 400:
                        return True, f"ready after {attempt} attempt(s)"
                    # Fallback endpoint
                    er2 = await client.post(f"{host}/api/embeddings", json={"model": "bge-m3", "prompt": "healthcheck"})
                    if er2.status_code < 400:
                        return True, f"ready after {attempt} attempt(s)"
                    last = f"embed status {er.status_code}/{er2.status_code}"
                else:
                    last = f"tags status {r.status_code}"
            except Exception as exc:
                last = str(exc)[:200]
            await asyncio.sleep(delay)
    return False, last



async def mutating_test():
    if not db_url:
        print(json.dumps({"error": "DATABASE_URL not set"}, indent=2))
        return 1
    if "prisma.io" in db_url:
        print(json.dumps({"error": "Refusing to run mutating test against Prisma-managed database"}, indent=2))
        return 1

    ok, detail = await _wait_for_ollama(ollama_host)
    if not ok:
        print(json.dumps({"mutating": True, "error": "Ollama not ready for embeddings", "detail": detail, "ollama_host": ollama_host}, indent=2))
        return 1
    print(f"Ollama readiness: {detail}", flush=True)

    schema_name = "pgai_e2e_" + uuid.uuid4().hex[:12]
    if not re.fullmatch(r"pgai_e2e_[0-9a-f]{12}", schema_name):
        print(json.dumps({"error": "invalid scratch schema name"}, indent=2))
        return 1

    qschema = '"' + schema_name + '"'
    eng = make_engine(db_url)
    inserted = 8
    vectorizer_id = None
    try:
        async with eng.begin() as conn:
            # Extensions (idempotent, additive)
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS ai CASCADE"))
            await conn.execute(text(f"CREATE SCHEMA {qschema}"))
            await conn.execute(text(f"CREATE TABLE {qschema}.pgai_e2e_meta (created_at timestamptz NOT NULL DEFAULT now())"))
            await conn.execute(text(f"INSERT INTO {qschema}.pgai_e2e_meta DEFAULT VALUES"))
            await conn.execute(text(f"""
                CREATE TABLE {qschema}.docs (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    content text NOT NULL
                )
            """))
            chunks = [
                "Section 33 of the Companies Act 2016: constitution binds members only.",
                "PDPA Malaysia: personal data protection and cross-border data flows.",
                "Cyber Security Act 2024: NACSA powers and critical information infrastructure.",
                "ESG mandatory reporting and greenwashing liability under Bursa Malaysia rules.",
                "Arbitration Act 2005: stay of proceedings for non-parties.",
                "Unjust enrichment limitation period under Malaysian law.",
                "Human rights conventions enforcement in Malaysia.",
                "Digital assets and cryptocurrency regulation 2025.",
            ]
            for ch in chunks:
                await conn.execute(text(f"INSERT INTO {qschema}.docs (content) VALUES (:c)"), {"c": ch})

        async with eng.begin() as conn:
            result = await conn.execute(text(f"""
                SELECT ai.create_vectorizer(
                    '{schema_name}.docs'::regclass,
                    loading => ai.loading_column('content'),
                    embedding => ai.embedding_ollama(
                        model => 'bge-m3',
                        dimensions => 1024,
                        base_url => :ollama_host
                    ),
                    chunking => ai.chunking_none(),
                    formatting => ai.formatting_python_template('$chunk'),
                    scheduling => ai.scheduling_timescaledb(schedule_interval => interval '5 minutes'),
                    processing => ai.processing_default(batch_size => 50, concurrency => 1)
                )
            """), {"ollama_host": ollama_host})
            vectorizer_id = result.scalar()
            if vectorizer_id is None:
                raise RuntimeError("ai.create_vectorizer did not return a vectorizer id")

        # Trigger vectorization. Try synchronous run forms.
        embeddings_ready = False
        last_error = None
        for _ in range(15):
            async with eng.begin() as conn:
                for sql in (
                    "SELECT ai.vectorizer_run(:id, batch_size => :batch)",
                    "SELECT ai.vectorizer_run(:id)",
                ):
                    try:
                        await conn.execute(text(sql), {"id": vectorizer_id, "batch": 10})
                    except Exception as exc:
                        last_error = str(exc)
            await asyncio.sleep(2)
            async with eng.connect() as conn:
                # discover destination table
                dest = (await conn.execute(text(
                    "SELECT target_schema, target_table FROM ai.vectorizer WHERE id = :id"
                ), {"id": vectorizer_id})).first()
                if dest:
                    target_schema, target_table = dest[0], dest[1]
                else:
                    tables = (await conn.execute(text(
                        "SELECT table_name FROM information_schema.tables WHERE table_schema = :s AND table_name <> 'docs'"
                    ), {"s": schema_name})).scalars().all()
                    target_table = next((t for t in tables if "embed" in t or "vector" in t), (tables[0] if tables else None))
                    target_schema = schema_name
                if target_table:
                    try:
                        cnt = (await conn.execute(text(
                            f'SELECT count(*) FROM "{target_schema}"."{target_table}" WHERE embedding IS NOT NULL'
                        ))).scalar()
                        dim_ok = (await conn.execute(text(
                            f'SELECT count(*) FROM "{target_schema}"."{target_table}" WHERE embedding IS NOT NULL AND vector_dims(embedding) = 1024'
                        ))).scalar()
                        if cnt is not None and dim_ok is not None and cnt >= inserted and dim_ok == cnt:
                            embeddings_ready = True
                            break
                    except Exception as exc:
                        last_error = str(exc)
            if embeddings_ready:
                break

        # Final verification
        async with eng.connect() as conn:
            dest = (await conn.execute(text(
                "SELECT target_schema, target_table FROM ai.vectorizer WHERE id = :id"
            ), {"id": vectorizer_id})).first()
            target_schema = dest[0] if dest else schema_name
            target_table = dest[1] if dest else None
            if not target_table:
                tables = (await conn.execute(text(
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = :s AND table_name <> 'docs'"
                ), {"s": schema_name})).scalars().all()
                target_table = next((t for t in tables if "embed" in t or "vector" in t), (tables[0] if tables else None))
            if not target_table:
                raise RuntimeError("could not locate vectorizer destination table")
            total = (await conn.execute(text(
                f'SELECT count(*) FROM "{target_schema}"."{target_table}"'
            ))).scalar()
            non_null = (await conn.execute(text(
                f'SELECT count(*) FROM "{target_schema}"."{target_table}" WHERE embedding IS NOT NULL'
            ))).scalar()
            dim_ok = (await conn.execute(text(
                f'SELECT count(*) FROM "{target_schema}"."{target_table}" WHERE embedding IS NOT NULL AND vector_dims(embedding) = 1024'
            ))).scalar()
            report = {
                "mutating": True,
                "scratch_schema": schema_name,
                "vectorizer_id": vectorizer_id,
                "target_schema": target_schema,
                "target_table": target_table,
                "inserted_chunks": inserted,
                "destination_rows": total,
                "embeddings_non_null": non_null,
                "embeddings_correct_dim": dim_ok,
                "last_error": last_error,
            }
            print(json.dumps(report, indent=2))
            if not embeddings_ready or (non_null or 0) < inserted or dim_ok != non_null:
                print("\nFAIL: vectorizer did not generate expected embeddings.")
                return 1
            print("\nPASS: vectorizer generated and verified embeddings end-to-end.")
            return 0
    except Exception as exc:
        print(json.dumps({"mutating": True, "scratch_schema": schema_name, "error": str(exc)[:1000]}, indent=2))
        return 1
    finally:
        try:
            async with eng.begin() as conn:
                await conn.execute(text(f"DROP SCHEMA IF EXISTS {qschema} CASCADE"))
        except Exception as exc:
            print(f"WARNING: cleanup failed for {schema_name}: {exc}")
        await eng.dispose()


async def cleanup_stale(max_age_minutes: int):
    if not db_url:
        print(json.dumps({"error": "DATABASE_URL not set"}, indent=2))
        return 1
    if "prisma.io" in db_url:
        print(json.dumps({"error": "Refusing to clean up on Prisma-managed database"}, indent=2))
        return 1
    eng = make_engine(db_url)
    dropped = []
    skipped = []
    try:
        async with eng.begin() as conn:
            schemas = (await conn.execute(text(
                "SELECT nspname FROM pg_namespace WHERE nspname LIKE 'pgai_e2e_%'"
            ))).scalars().all()
            for schema_name in schemas:
                if not re.fullmatch(r"pgai_e2e_[0-9a-f]{12}", schema_name):
                    skipped.append({"schema": schema_name, "reason": "name does not match expected pattern"})
                    continue
                qschema = '"' + schema_name + '"'
                reg = (await conn.execute(text("SELECT to_regclass(:name)"), {"name": f"{schema_name}.pgai_e2e_meta"})).scalar()
                if reg is None:
                    skipped.append({"schema": schema_name, "reason": "missing metadata table"})
                    continue
                created_at = (await conn.execute(text(f"SELECT created_at FROM {qschema}.pgai_e2e_meta ORDER BY created_at LIMIT 1"))).scalar()
                if created_at is None:
                    skipped.append({"schema": schema_name, "reason": "missing created_at"})
                    continue
                age = (await conn.execute(text("SELECT now() - :ts"), {"ts": created_at})).scalar()
                if age is None or age.total_seconds() < max_age_minutes * 60:
                    skipped.append({"schema": schema_name, "reason": f"too young ({age})"})
                    continue
                await conn.execute(text(f"DROP SCHEMA IF EXISTS {qschema} CASCADE"))
                dropped.append({"schema": schema_name, "age": str(age)})
    finally:
        await eng.dispose()
    print(json.dumps({"cleanup_stale": True, "max_age_minutes": max_age_minutes, "dropped": dropped, "skipped": skipped}, indent=2))
    return 0




def main():
    parser = argparse.ArgumentParser(description="pgai readiness and end-to-end vectorizer check")
    parser.add_argument("--mutating", action="store_true", help="Run a real mutating end-to-end vectorizer test in an isolated scratch schema")
    parser.add_argument("--cleanup-stale", action="store_true", help="Drop stale pgai_e2e_* scratch schemas older than --max-age-minutes")
    parser.add_argument("--max-age-minutes", type=int, default=60, help="Age threshold for --cleanup-stale (default: 60)")
    args = parser.parse_args()
    if args.cleanup_stale:
        return asyncio.run(cleanup_stale(args.max_age_minutes))
    if args.mutating:
        return asyncio.run(mutating_test())
    return asyncio.run(read_only_report())


if __name__ == "__main__":
    raise SystemExit(main())
