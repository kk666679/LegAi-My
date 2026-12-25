from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Any

from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_sessionmaker

DEFAULT_REPORT = "docs/release/evidence/pgai-vectorizer-setup-report.json"


async def inspect_state() -> dict[str, Any]:
    settings = get_settings()
    sm = get_sessionmaker()
    report: dict[str, Any] = {
        "ok": False,
        "database_url_set": bool(settings.database_url),
        "embedding_model": settings.embedding_model,
        "embedding_dimensions": settings.embedding_dimensions,
        "ollama_host": settings.ollama_host,
        "actions": [],
        "warnings": [],
    }
    async with sm() as session:
        ext = (await session.execute(text("SELECT extname, extversion FROM pg_extension ORDER BY extname"))).all()
        report["extensions"] = [{"name": e[0], "version": e[1]} for e in ext]
        has_ai = any(e[0] == "ai" for e in ext)
        has_vector = any(e[0] == "vector" for e in ext)
        has_vectorscale = any(e[0] == "vectorscale" for e in ext)
        report["has_ai"] = has_ai
        report["has_vector"] = has_vector
        report["has_vectorscale"] = has_vectorscale

        col = (
            await session.execute(
                text(
                    """
                    SELECT column_name, data_type, udt_name
                    FROM information_schema.columns
                    WHERE table_schema='legal_platform' AND table_name='legal_chunk' AND column_name='embedding'
                    """
                )
            )
        ).mappings().first()
        report["legal_chunk_embedding_column"] = dict(col) if col else None

        counts = (
            await session.execute(
                text(
                    """
                    SELECT count(*) AS total_chunks,
                           count(*) FILTER (WHERE embedding IS NOT NULL) AS embedded_chunks
                    FROM legal_platform.legal_chunk
                    """
                )
            )
        ).mappings().one()
        report["chunk_counts"] = {k: int(v) for k, v in dict(counts).items()}

        if has_ai:
            try:
                vecs = (
                    await session.execute(
                        text("SELECT id, name, source_table::text AS source_table, target_table::text AS target_table, pending_items FROM ai.vectorizer_status")
                    )
                ).mappings().all()
                report["vectorizers"] = [dict(r) for r in vecs]
            except Exception as exc:
                report["vectorizers_error"] = str(exc)[:300]
                report["vectorizers"] = []

        # Conflict guard: do NOT create in-place vectorizer when embedding column already exists.
        if report["legal_chunk_embedding_column"] is not None:
            report["warnings"].append(
                "Existing legal_platform.legal_chunk.embedding column detected. "
                "In-place ai.create_vectorizer on legal_chunk is unsafe/conflicting and is disabled by this script. "
                "Use a dedicated destination table/view or a new vectorizer-managed source table; preserve existing embeddings."
            )

        report["ok"] = True
    return report


async def maybe_create_destination(args: argparse.Namespace, report: dict[str, Any]) -> dict[str, Any]:
    """Optionally create a SAFE sidecar destination table for pgai/vectorizer outputs.

    This never drops/alters existing legal_chunk.embedding. It creates additive objects only.
    """
    if not args.create_sidecar:
        return report
    sm = get_sessionmaker()
    schema = args.schema
    table = args.destination_table
    if not table.replace("_", "").isalnum():
        raise ValueError("destination_table must be alphanumeric/underscore")
    fq = f"{schema}.{table}"
    async with sm() as session:
        async with session.begin():
            await session.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
            await session.execute(
                text(
                    f"""
                    CREATE TABLE IF NOT EXISTS {fq} (
                      id bigserial PRIMARY KEY,
                      source_chunk_id bigint NOT NULL REFERENCES legal_platform.legal_chunk(id) ON DELETE CASCADE,
                      matter_id uuid NOT NULL,
                      content text NOT NULL,
                      embedding vector({args.dimensions}),
                      model text NOT NULL DEFAULT :model,
                      created_at timestamptz NOT NULL DEFAULT now(),
                      updated_at timestamptz NOT NULL DEFAULT now(),
                      UNIQUE (source_chunk_id, model)
                    )
                    """
                ),
                {"model": args.model},
            )
            await session.execute(text(f"CREATE INDEX IF NOT EXISTS idx_{table}_matter ON {fq}(matter_id)"))
            await session.execute(text(f"CREATE INDEX IF NOT EXISTS idx_{table}_source ON {fq}(source_chunk_id)"))
        report["actions"].append({"action": "create_sidecar_destination", "table": fq, "status": "ok", "destructive": False})
    return report


async def amain() -> int:
    p = argparse.ArgumentParser(description="Safe pgai/vectorizer inspection and additive sidecar setup. Never drops/overwrites existing embeddings.")
    p.add_argument("--report", default=DEFAULT_REPORT)
    p.add_argument("--create-sidecar", action="store_true", help="Create additive sidecar destination table (no changes to legal_chunk.embedding)")
    p.add_argument("--schema", default="legal_platform")
    p.add_argument("--destination-table", default="legal_chunk_embeddings_pgai")
    p.add_argument("--model", default=None)
    p.add_argument("--dimensions", type=int, default=None)
    args = p.parse_args()

    settings = get_settings()
    args.model = args.model or settings.embedding_model
    args.dimensions = args.dimensions or settings.embedding_dimensions

    report = await inspect_state()
    report = await maybe_create_destination(args, report)
    report["timestamp"] = __import__("datetime").datetime.now().astimezone().isoformat()
    report["safe_policy"] = {
        "drop_existing_embeddings": False,
        "overwrite_existing_embeddings": False,
        "alter_prisma_public": False,
        "in_place_vectorizer_on_legal_chunk_with_embedding_column": False,
    }
    out = Path(args.report)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(amain()))