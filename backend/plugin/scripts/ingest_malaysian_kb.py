from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from sqlalchemy import text

from app.core.db import SessionLocal
from app.services.kb import parse_kb_with_frontmatter, section_to_legal_document


async def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Ingest Malaysian legal KB markdown into PostgreSQL "
            "legal_platform.legal_document."
        )
    )
    parser.add_argument("--file", default="docs/kb/malaysian-legal-developments-2022-2026.md")
    parser.add_argument("--kb-id", default="my-legal-dev-2022-2026")
    parser.add_argument("--matter-id", default="00000000-0000-0000-0000-000000000000")
    args = parser.parse_args()

    content = Path(args.file).read_text(encoding="utf-8")
    frontmatter, sections = parse_kb_with_frontmatter(content, kb_id=args.kb_id)
    staged = 0
    async with SessionLocal() as session:
        async with session.begin():
            await session.execute(
                text("SELECT set_config('app.matter_id', :mid, true)"),
                {"mid": args.matter_id},
            )
            for section in sections:
                doc = section_to_legal_document(args.kb_id, section, frontmatter)
                await session.execute(
                    text(
                        """
                        INSERT INTO legal_platform.legal_document
                          (matter_id, doc_type, jurisdiction, legal_system, language,
                           in_force, privilege, source_id, citation, title, body, meta)
                        VALUES
                          (CAST(:matter_id AS uuid), :doc_type, :jurisdiction, :legal_system,
                           :language, :in_force, :privilege, :source_id, :citation, :title,
                           :body, CAST(:meta AS jsonb))
                        ON CONFLICT (matter_id, source_id) DO UPDATE SET
                          title=EXCLUDED.title, body=EXCLUDED.body, meta=EXCLUDED.meta,
                          citation=EXCLUDED.citation, updated_at=now()
                        """
                    ),
                    {**doc, "matter_id": args.matter_id, "meta": json.dumps(doc["meta"])},
                )
                staged += 1
    print(json.dumps({
        "ok": True, "kb_id": args.kb_id,
        "staged_sections": staged,
        "verification_status": "draft_unverified",
    }, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
