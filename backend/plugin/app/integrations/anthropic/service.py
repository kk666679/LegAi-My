from __future__ import annotations

from typing import Any

from app.integrations.anthropic.client import AnthropicClient


def _text_from_message(data: dict[str, Any]) -> str:
    parts: list[str] = []
    for block in data.get("content", []) or []:
        if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str):
            parts.append(block["text"])
    return "\n".join(parts).strip()


class AnthropicLegalService:
    def __init__(self, client: AnthropicClient):
        self.client = client

    async def _run(self, *, model: str, system: str, prompt: str, max_tokens: int = 2048) -> dict[str, Any]:
        data = await self.client.messages(
            {
                "model": model,
                "max_tokens": max_tokens,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
            }
        )
        return {"text": _text_from_message(data), "raw": data}

    async def summarize(self, *, model: str, text: str) -> dict[str, Any]:
        return await self._run(model=model, system="You are a careful legal assistant for Malaysian legal work.", prompt=f"Summarize this legal document with parties, obligations, dates, and risks:\n\n{text}")

    async def review_contract(self, *, model: str, text: str) -> dict[str, Any]:
        return await self._run(model=model, system="You are a contract review assistant. Be precise and cite clauses from the provided text.", prompt=f"Review this contract. Identify risky clauses, missing protections, and negotiation points. Return structured JSON.\n\n{text}")

    async def extract_clauses(self, *, model: str, text: str) -> dict[str, Any]:
        return await self._run(model=model, system="Extract structured legal information.", prompt=f"Extract key clauses and entities as JSON (parties, dates, governing_law, payment, termination, indemnity, confidentiality, dispute_resolution, liability).\n\n{text}")

    async def compare_documents(self, *, model: str, a: str, b: str) -> dict[str, Any]:
        return await self._run(model=model, system="Compare legal documents precisely.", prompt=f"Compare Document A and Document B. Return material differences, risk changes, and missing clauses.\n\nDocument A:\n{a}\n\nDocument B:\n{b}")

    async def identify_issues(self, *, model: str, text: str) -> dict[str, Any]:
        return await self._run(model=model, system="Identify legal issues conservatively. Do not fabricate authorities.", prompt=f"Identify legal issues and red flags in this text. Return JSON with issues[], assumptions[], and missing_information[].\n\n{text}")
