from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.services.embeddings import EmbeddingService


@dataclass
class BackfillCheckpoint:
    run_id: str
    matter_id: str | None
    legal_document_id: int | None
    batch_size: int
    last_chunk_id: int
    processed: int
    embedded: int
    skipped: int
    errors: list[str]
    started_at: float
    updated_at: float
    completed: bool = False


def _ckpt_path(path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_checkpoint(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _save_checkpoint(path: Path, data: BackfillCheckpoint) -> None:
    path.write_text(json.dumps(asdict(data), indent=2, ensure_ascii=False), encoding="utf-8")


async def _provider_ready(embedding: EmbeddingService) -> tuple[bool, str]:
    try:
        vec = await embedding.embed_query("embedding readiness probe")
        if not vec:
            return False, "empty embedding"
        if len(vec) != embedding.provider.dimensions:
            return False, f"dimension mismatch: got {len(vec)} expected {embedding.provider.dimensions}"
        return True, "ok"
    except Exception as exc:
        return False, str(exc)[:300]


async def backfill(args: argparse.Namespace) -> dict[str, Any]:
    settings = get_settings()
    sm = get_sessionmaker()
    ckpt_file = _ckpt_path(args.checkpoint)
    existing = _load_checkpoint(ckpt_file)
    run_id = args.run_id or (existing or {}).get("run_id") or hashlib.sha256(f"{time.time()}:{args.matter_id}:{args.legal_document_id}".encode()).hexdigest()[:16]
    last_chunk_id = int((existing or {}).get("last_chunk_id", 0))
    processed = int((existing or {}).get("processed", 0))
    embedded = int((existing or {}).get("embedded", 0))
    skipped = int((existing or {}).get("skipped", 0))
    errors = list((existing or {}).get("errors", []))
    started_at = float((existing or {}).get("started_at", time.time()))

    ckpt = BackfillCheckpoint(
        run_id=run_id,
        matter_id=args.matter_id,
        legal_document_id=args.legal_document_id,
        batch_size=args.batch_size,
        last_chunk_id=last_chunk_id,
        processed=processed,
        embedded=embedded,
        skipped=skipped,
        errors=errors[-20:],
        started_at=started_at,
        updated_at=time.time(),
        completed=False,
    )
    _save_checkpoint(ckpt_file, ckpt)

    async with sm() as session:
        embedding = EmbeddingService(session=session)
        ok, detail = await _provider_ready(embedding)
        report: dict[str, Any] = {
            "ok": False,
            "run_id": run_id,
            "checkpoint": str(ckpt_file),
            "provider_ready": ok,
            "provider_detail": detail,
            "model": settings.embedding_model,
            "dimensions": settings.embedding_dimensions,
            "matter_id": args.matter_id,
            "legal_document_id": args.legal_document_id,
            "batch_size": args.batch_size,
            "dry_run": args.dry_run,
            "processed": processed,
            "embedded": embedded,
            "skipped": skipped,
            "errors": errors[-20:],
        }
        if not ok:
            report["error"] = f"Embedding provider not ready: {detail}"
            _save_checkpoint(ckpt_file, ckpt)
            return report

        where = ["c.embedding IS NULL"]
        params: dict[str, Any] = {
            "limit": args.batch_size,
            "last_chunk_id": ckpt.last_chunk_id,
        }
        if args.matter_id:
            where.append("c.matter_id = CAST(:matter_id AS uuid)")
            params["matter_id"] = args.matter_id
        if args.legal_document_id:
            where.append("c.document_id = :legal_document_id")
            params["legal_document_id"] = args.legal_document_id
        where_sql = " AND ".join(where)

        while True:
            params["last_chunk_id"] = ckpt.last_chunk_id
            rows = (
                await session.execute(
                    text(
                        f"""
                        SELECT c.id, c.content
                        FROM legal_platform.legal_chunk c
                        WHERE {where_sql}
                          AND c.id > :last_chunk_id
                        ORDER BY c.id
                        LIMIT :limit
                        """
                    ),
                    params,
                )
            ).mappings().all()
            if not rows:
                break

            batch = [dict(r) for r in rows]
            if args.dry_run:
                ckpt.processed += len(batch)
                ckpt.skipped += len(batch)
                ckpt.last_chunk_id = int(batch[-1]["id"])
                ckpt.updated_at = time.time()
                _save_checkpoint(ckpt_file, ckpt)
                if args.max_batches and (ckpt.processed // max(1, args.batch_size)) >= args.max_batches:
                    break
                continue

            # Idempotent: only rows with embedding IS NULL selected; update sets embedding only when NULL.
            texts = [str(r.get("content") or "") for r in batch]
            try:
                vectors = await embedding.embed_texts(texts)
            except Exception as exc:
                ckpt.errors.append(f"embed_batch:{batch[0]['id']}:{str(exc)[:200]}")
                ckpt.errors = ckpt.errors[-20:]
                ckpt.updated_at = time.time()
                _save_checkpoint(ckpt_file, ckpt)
                break

            for row, vec in zip(batch, vectors, strict=False):
                ckpt.processed += 1
                ckpt.last_chunk_id = int(row["id"])
                if not vec or len(vec) != settings.embedding_dimensions:
                    ckpt.skipped += 1
                    ckpt.errors.append(f"bad_vector:{row['id']}")
                    continue
                vec_lit = "[" + ",".join(f"{x:.8f}" for x in vec) + "]"
                await session.execute(
                    text(
                        """
                        UPDATE legal_platform.legal_chunk
                        SET embedding = CAST(:embedding AS vector), updated_at = now()
                        WHERE id = :id AND embedding IS NULL
                        """
                    ),
                    {"id": row["id"], "embedding": vec_lit},
                )
                ckpt.embedded += 1

            await session.commit()
            ckpt.updated_at = time.time()
            ckpt.errors = ckpt.errors[-20:]
            _save_checkpoint(ckpt_file, ckpt)

            if args.max_batches and ((ckpt.processed + ckpt.skipped) // max(1, args.batch_size)) >= args.max_batches:
                break

        # Completion: no remaining NULL embeddings in scope.
        rem_params: dict[str, Any] = {}
        rem_where = ["embedding IS NULL"]
        if args.matter_id:
            rem_where.append("matter_id = CAST(:matter_id AS uuid)")
            rem_params["matter_id"] = args.matter_id
        if args.legal_document_id:
            rem_where.append("document_id = :legal_document_id")
            rem_params["legal_document_id"] = args.legal_document_id
        remaining = (
            await session.execute(
                text(f"SELECT count(*) FROM legal_platform.legal_chunk WHERE {' AND '.join(rem_where)}"),
                rem_params,
            )
        ).scalar_one()
        ckpt.completed = int(remaining) == 0
        ckpt.updated_at = time.time()
        _save_checkpoint(ckpt_file, ckpt)

        report.update(
            {
                "ok": len(ckpt.errors) == 0,
                "processed": ckpt.processed,
                "embedded": ckpt.embedded,
                "skipped": ckpt.skipped,
                "errors": ckpt.errors,
                "last_chunk_id": ckpt.last_chunk_id,
                "remaining_null_embeddings_in_scope": int(remaining),
                "completed": ckpt.completed,
                "checkpoint": str(ckpt_file),
            }
        )
        return report


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Idempotent, checkpointed embedding backfill for legal_platform.legal_chunk.")
    p.add_argument("--matter-id", default=None, help="Scope to a single matter UUID")
    p.add_argument("--legal-document-id", type=int, default=None, help="Scope to a single legal_document id")
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--max-batches", type=int, default=0, help="0 = no limit")
    p.add_argument("--checkpoint", default="docs/release/evidence/embedding-backfill-checkpoint.json")
    p.add_argument("--run-id", default=None)
    p.add_argument("--dry-run", action="store_true", help="Scan/count only; no embedding updates")
    p.add_argument("--report", default="docs/release/evidence/embedding-backfill-report.json")
    return p.parse_args()


async def amain() -> int:
    args = parse_args()
    if args.max_batches < 0:
        args.max_batches = 0
    report = await backfill(args)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report.get("ok") or report.get("dry_run") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(amain()))