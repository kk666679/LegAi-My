from __future__ import annotations

from typing import Any

from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.logging import get_logger
from app.services.scraper import ScrapedAct

log = get_logger(__name__)
settings = get_settings()



async def ingest_act(act: ScrapedAct) -> dict[str, Any]:
    """Ingest a single scraped Act into the acts table."""
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        async with session.begin():
            await session.execute(
                text(
                    """
                    INSERT INTO acts (act_number, title, source_url, pdf_url, full_text)
                    VALUES (:act_number, :title, :source_url, :pdf_url, :full_text)
                    ON CONFLICT (act_number) DO UPDATE SET
                      title=EXCLUDED.title,
                      source_url=EXCLUDED.source_url,
                      pdf_url=EXCLUDED.pdf_url,
                      full_text=EXCLUDED.full_text,
                      fetched_at=now()
                    """
                ),
                {
                    "act_number": act.act_number,
                    "title": act.title,
                    "source_url": act.source_url,
                    "pdf_url": act.pdf_url,
                    "full_text": act.full_text,
                },
            )
            await session.commit()
    log.info("act_ingested", act_number=act.act_number, title=act.title)
    return {"act_number": act.act_number, "title": act.title, "status": "ingested"}


async def ingest_acts(acts: list[ScrapedAct]) -> list[dict[str, Any]]:
    results = []
    for act in acts:
        try:
            r = await ingest_act(act)
            results.append(r)
        except Exception as exc:
            log.exception("act_ingest_failed", act_number=act.act_number, error=str(exc))
            results.append({"act_number": act.act_number, "status": "failed", "error": str(exc)})
    return results


async def create_act_embeddings(act_number: int) -> dict[str, Any]:
    """Create pgai embeddings for an Act's full_text.

    Uses pgai's ollama_embed with the configured embedding model (bge-m3, 1024-dim).
    Requires ai extension and an embedding destination/vectorizer configured for acts.
    """

    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        async with session.begin():
            # Ensure acts_embeddings table exists (created by pgai vectorizer or manual)
            await session.execute(
                text(
                    """
                    INSERT INTO acts_embeddings (source_id, chunk, embedding)
                    SELECT a.id, left(a.full_text, 2000),
                           ai.ollama_embed(:model, left(a.full_text, 2000), host => :host)
                    FROM acts a
                    WHERE a.act_number = :act_number
                      AND NOT EXISTS (
                        SELECT 1 FROM acts_embeddings e WHERE e.source_id = a.id
                      )
                    """
                ),
                {"act_number": act_number, "model": settings.embedding_model, "host": settings.ollama_host},
            )

            await session.commit()
    return {"act_number": act_number, "status": "embedded"}
