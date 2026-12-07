from __future__ import annotations

import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm.tgi import LLMRouter, LLMUnavailableError, TGIClient
from app.services.citations import CitationGate
from app.services.retrieval import RetrievalService

log = get_logger(__name__)
settings = get_settings()


class RAGService:
    """Grounded RAG: retrieve -> context assemble -> LLM generate -> citation gate."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.retrieval = RetrievalService(session)

    async def query(
        self,
        *,
        matter_id: str,
        query: str,
        top_k: int = 8,
        jurisdiction: str | None = None,
        language: str | None = None,
        verified_only: bool = False,
        include_context: bool = False,
    ) -> dict[str, Any]:
        results = await self.retrieval.hybrid_search(
            query=query,
            matter_id=matter_id,
            jurisdiction=jurisdiction,
            language=language,
            verified_only=verified_only,
            limit=max(1, min(top_k, 30)),
        )
        sources = [self._to_source(r) for r in results]
        context = self._build_context(results)

        llm_configured = bool(settings.tgi_small_url) and settings.tgi_small_url.strip() not in {"", "http://localhost:8081/v1"}
        if not llm_configured:
            answer = self._fallback_answer(query, sources)
            resp = {
                "answer": answer,
                "sources": sources,
                "citations": self._citations_from_sources(sources),
                "draft_only": True,
                "verification_status": "draft_unverified",
                "retrieval_count": len(results),
                "model": None,
                "grounded": bool(results),
            }
            if include_context:
                resp["context"] = context
            return resp

        router = LLMRouter(
            small=TGIClient(
                base_url=settings.tgi_small_url,
                model_name=settings.small_model_name,
                api_key=settings.tgi_api_key or settings.ollama_api_key,
            ),
            large=TGIClient(
                base_url=settings.tgi_large_url,
                model_name=settings.large_model_name,
                api_key=settings.tgi_api_key or settings.ollama_api_key,
            ),
        )
        client = router.for_role("analysis")
        system = (
            "You are Legai-My, a Malaysian legal RAG assistant. "
            "Answer ONLY using retrieved evidence. Do not fabricate citations, statutes, cases, or facts. "
            "If evidence is insufficient, say so clearly. "
            "Every material legal claim must cite a provided source_id/citation. "
            "Output must be draft assistance for qualified human review."
        )
        user = self._build_prompt(query=query, sources=sources, context=context)
        try:
            chat = await client.chat(
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                temperature=0.1,
                max_tokens=1200,
            )
            answer = (chat.get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
            model = chat.get("model", client.model_name)
        except LLMUnavailableError as exc:
            log.warning("rag_llm_unavailable_fallback", error=str(exc))
            answer = self._fallback_answer(query, sources)
            model = None
        except Exception as exc:
            log.warning("rag_llm_failed_fallback", error=str(exc))
            answer = self._fallback_answer(query, sources)
            model = None

        citations = self._citations_from_sources(sources)
        gate = CitationGate(self.session)
        findings, passed = await gate.apply(
            matter_id=self._as_uuid(matter_id),
            findings=[{"claim": answer, "citations": citations, "summary": answer[:500]}],
            run_id=self._as_uuid("00000000-0000-0000-0000-000000000000"),
        )
        verification_status = "verified" if passed else "draft_unverified"
        resp = {
            "answer": answer,
            "sources": sources,
            "citations": citations,
            "draft_only": not passed,
            "verification_status": verification_status,
            "retrieval_count": len(results),
            "model": model,
            "grounded": bool(results),
            "citation_gate": findings[0].get("citation_verification") if findings else {"all_passed": passed},
        }
        if include_context:
            resp["context"] = context
        return resp

    @staticmethod
    def _as_uuid(value: str):
        import uuid

        try:
            return uuid.UUID(str(value))
        except Exception:
            return uuid.UUID("00000000-0000-0000-0000-000000000000")

    @staticmethod
    def _to_source(row: dict[str, Any]) -> dict[str, Any]:
        content = str(row.get("content") or "")
        return {
            "chunk_id": row.get("id"),
            "document_id": row.get("document_id"),
            "source_id": row.get("source_id"),
            "citation": row.get("citation"),
            "title": row.get("title"),
            "paragraph_ref": row.get("paragraph_ref"),
            "page_ref": row.get("page_ref"),
            "score": float(row.get("rrf_score") or row.get("lex_score") or 0.0),
            "excerpt": content[:500],
            "jurisdiction": row.get("jurisdiction"),
            "language": row.get("language"),
        }

    @staticmethod
    def _citations_from_sources(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for s in sources:
            key = str(s.get("citation") or s.get("source_id") or s.get("chunk_id"))
            if key in seen:
                continue
            seen.add(key)
            out.append(
                {
                    "citation": s.get("citation") or s.get("source_id"),
                    "source_id": s.get("source_id"),
                    "chunk_id": s.get("chunk_id"),
                    "document_id": s.get("document_id"),
                    "title": s.get("title"),
                    "paragraph_ref": s.get("paragraph_ref"),
                    "page_ref": s.get("page_ref"),
                }
            )
        return out

    @staticmethod
    def _build_context(results: list[dict[str, Any]], max_chars: int = 12000) -> list[dict[str, Any]]:
        ctx: list[dict[str, Any]] = []
        total = 0
        for r in results:
            excerpt = str(r.get("content") or "")
            remaining = max_chars - total
            if remaining <= 0:
                break
            excerpt = excerpt[: min(len(excerpt), remaining, 1200)]
            total += len(excerpt)
            ctx.append(
                {
                    "chunk_id": r.get("id"),
                    "source_id": r.get("source_id"),
                    "citation": r.get("citation"),
                    "title": r.get("title"),
                    "paragraph_ref": r.get("paragraph_ref"),
                    "page_ref": r.get("page_ref"),
                    "text": excerpt,
                }
            )
        return ctx

    @staticmethod
    def _build_prompt(*, query: str, sources: list[dict[str, Any]], context: list[dict[str, Any]]) -> str:
        return (
            f"Question:\n{query}\n\n"
            "Retrieved evidence (use only this):\n"
            f"{json.dumps(context, ensure_ascii=False, default=str)}\n\n"
            "Instructions:\n"
            "- Provide a concise answer grounded in evidence.\n"
            "- Cite source_id/citation for each key claim.\n"
            "- If evidence is insufficient, say 'Insufficient evidence in retrieved sources.'\n"
            "- Mark output as draft for human review.\n"
        )

    @staticmethod
    def _fallback_answer(query: str, sources: list[dict[str, Any]]) -> str:
        if not sources:
            return (
                "Insufficient evidence in retrieved sources. "
                "No relevant matter-scoped documents were retrieved. "
                "This is draft assistance for qualified human review."
            )
        top = sources[:3]
        lines = ["Draft answer based on retrieved evidence (LLM unavailable):"]
        for s in top:
            cite = s.get("citation") or s.get("source_id") or "unknown"
            excerpt = (s.get("excerpt") or "").strip().replace("\n", " ")[:220]
            lines.append(f"- [{cite}] {excerpt}")
        lines.append("This is draft assistance for qualified human review; verify citations and applicability.")
        return "\n".join(lines)
