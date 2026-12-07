from __future__ import annotations

from typing import Any


class DraftingService:
    async def draft(self, *, instruction: str, document_type: str = "memo", matter_id: str | None = None, jurisdiction: str = "MY") -> dict[str, Any]:
        # Fail-closed drafting: return structured draft scaffold; real LLM generation is routed through AgentService/RAG.
        return {
            "draft_only": True,
            "verification_status": "draft_unverified",
            "document_type": document_type,
            "jurisdiction": jurisdiction,
            "matter_id": matter_id,
            "outline": [
                "Facts / instructions",
                "Issues",
                "Applicable law (verify citations)",
                "Analysis",
                "Risks / open questions",
                "Recommended next steps",
            ],
            "instruction_received": instruction[:2000],
        }
