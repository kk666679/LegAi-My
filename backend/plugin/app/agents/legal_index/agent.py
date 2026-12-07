from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.core.db import get_sessionmaker


class LegalIndexAgent(LegalAgent):
    agent_type = "legal-index"
    allowed_actions = {"index_document", "vector_store", "report_finding"}
    escalate_at_severity = Severity.low

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You ingest documents into PostgreSQL legal_document/legal_chunk tables. "
            + "When done, return done=true with finding containing indexed count and ids."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"documents": [{"content": goal, "title": "Inline document"}], "collection": "default"}
        except json.JSONDecodeError:
            input_data = {"documents": [{"content": goal, "title": "Inline document"}], "collection": "default"}
        documents: list[Any] = input_data.get("documents") or []
        if isinstance(documents, str):
            documents = [{"content": documents, "title": "Inline document"}]

        indexed_ids: list[dict[str, Any]] = []
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            async with session.begin():
                for i, doc in enumerate(documents):
                    if isinstance(doc, str):
                        doc = {"content": doc, "title": f"Document {i+1}"}
                    content = str(doc.get("content") or doc.get("text") or "")
                    if not content.strip():
                        continue
                    title = str(doc.get("title") or f"Indexed Document {i+1}")[:500]
                    source_id = str(doc.get("source_id") or f"index:{run_id}:{i}:{hashlib.sha256(content.encode('utf-8')).hexdigest()[:16]}")
                    meta_raw = doc.get("meta") if isinstance(doc, dict) else {}
                    meta: dict[str, Any] = {
                        **(meta_raw if isinstance(meta_raw, dict) else {}),
                        "source": "legal-index-agent",
                        "run_id": str(run_id),
                        "verification_status": "draft_unverified",
                        "draft_only": True,
                    }
                    row = (await session.execute(text(
                        """
                        INSERT INTO legal_platform.legal_document
                          (matter_id, doc_type, jurisdiction, legal_system, language, in_force, privilege, source_id, citation, title, body, meta, created_at, updated_at)
                        VALUES
                          (CAST(:matter_id AS uuid), :doc_type, :jurisdiction, :legal_system, :language, true, :privilege, :source_id, :citation, :title, :body, CAST(:meta AS jsonb), now(), now())
                        ON CONFLICT (matter_id, source_id) DO UPDATE SET
                          title=EXCLUDED.title, body=EXCLUDED.body, meta=EXCLUDED.meta, updated_at=now()
                        RETURNING id
                        """
                    ), {
                        "matter_id": str(matter_id),
                        "doc_type": str(doc.get("doc_type") or "other") if isinstance(doc, dict) else "other",
                        "jurisdiction": str(doc.get("jurisdiction") or "MY") if isinstance(doc, dict) else "MY",
                        "legal_system": str(doc.get("legal_system") or "common_law") if isinstance(doc, dict) else "common_law",
                        "language": str(doc.get("language") or "en") if isinstance(doc, dict) else "en",
                        "privilege": str(doc.get("privilege") or "confidential") if isinstance(doc, dict) else "confidential",
                        "source_id": source_id,
                        "citation": doc.get("citation") if isinstance(doc, dict) else None,
                        "title": title,
                        "body": content[:500000],
                        "meta": json.dumps(meta),
                    })).mappings().first()
                    if row is None:
                        continue
                    doc_id = int(row["id"])
                    # simple paragraph chunking
                    parts = [p.strip() for p in content.split("\n\n") if p.strip()]
                    chunks = []
                    buf = ""
                    for part in parts:
                        if len(buf) + len(part) + 2 > 1200 and buf:
                            chunks.append(buf)
                            buf = part
                        else:
                            buf = (buf + "\n\n" + part).strip() if buf else part
                    if buf:
                        chunks.append(buf)
                    if not chunks:
                        chunks = [content[:1200]]
                    for ci, ctext in enumerate(chunks):
                        await session.execute(text(
                            """
                            INSERT INTO legal_platform.legal_chunk
                              (document_id, matter_id, jurisdiction, legal_system, language, in_force, privilege, chunk_index, paragraph_ref, content, meta, created_at, updated_at)
                            VALUES
                              (:document_id, CAST(:matter_id AS uuid), :jurisdiction, :legal_system, :language, true, :privilege, :chunk_index, :paragraph_ref, :content, CAST(:meta AS jsonb), now(), now())
                            ON CONFLICT (document_id, chunk_index) DO UPDATE SET content=EXCLUDED.content, meta=EXCLUDED.meta, updated_at=now()
                            """
                        ), {
                            "document_id": doc_id,
                            "matter_id": str(matter_id),
                            "jurisdiction": str(doc.get("jurisdiction") or "MY"),
                            "legal_system": str(doc.get("legal_system") or "common_law"),
                            "language": str(doc.get("language") or "en"),
                            "privilege": str(doc.get("privilege") or "confidential"),
                            "chunk_index": ci,
                            "paragraph_ref": f"p{ci+1}",
                            "content": ctext,
                            "meta": json.dumps({"source": "legal-index-agent", "draft_only": True}),
                        })
                    indexed_ids.append({"source_id": source_id, "legal_document_id": doc_id, "chunks": len(chunks)})

        finding = {
            "indexed": len(indexed_ids),
            "ids": indexed_ids,
            "status": "indexed" if indexed_ids else "no_documents_indexed",
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=True,
            severity=Severity.low,
            tokens_used=0,
            steps=1,
            draft_only=True,
        )
