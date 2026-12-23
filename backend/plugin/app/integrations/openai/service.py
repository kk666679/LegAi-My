from __future__ import annotations

from typing import Any

from app.integrations.openai.client import OpenAIClient


def _text_from_response(data: dict[str, Any]) -> str:
    # Responses API convenience: output_text may exist; otherwise walk output.
    if isinstance(data.get("output_text"), str) and data["output_text"].strip():
        return data["output_text"]
    parts: list[str] = []
    for item in data.get("output", []) or []:
        if not isinstance(item, dict):
            continue
        for c in item.get("content", []) or []:
            if isinstance(c, dict) and c.get("type") in {"output_text", "text"} and isinstance(c.get("text"), str):
                parts.append(c["text"])
    return "\n".join(parts).strip()


class OpenAILegalService:
    def __init__(self, client: OpenAIClient):
        self.client = client

    async def summarize(self, *, model: str, text: str, context: str | None = None) -> dict[str, Any]:
        prompt = "Summarize the following legal document for a lawyer. Be precise, note parties, obligations, dates, and risks.\n\n"
        if context:
            prompt += f"Context:\n{context}\n\n"
        prompt += f"Document:\n{text}"
        data = await self.client.responses({"model": model, "input": prompt})
        return {"summary": _text_from_response(data), "raw": data}

    async def analyze_contract(self, *, model: str, text: str) -> dict[str, Any]:
        prompt = (
            "Analyze this contract. Return JSON with keys: parties, governing_law, key_obligations, "
            "payment_terms, termination, liability, indemnity, confidentiality, ip, dispute_resolution, "
            "missing_clauses, risks (array of {issue,severity,rationale}), overall_risk.\n\n"
            f"Contract:\n{text}"
        )
        data = await self.client.responses({
            "model": model,
            "input": prompt,
            "text": {"format": {"type": "json_object"}},
        })
        return {"analysis_text": _text_from_response(data), "raw": data}

    async def classify_document(self, *, model: str, text: str) -> dict[str, Any]:
        prompt = (
            "Classify this legal document. Return JSON with keys: document_type, confidence, jurisdiction, "
            "parties, key_dates, summary.\n\n"
            f"Document:\n{text}"
        )
        data = await self.client.responses({"model": model, "input": prompt, "text": {"format": {"type": "json_object"}}})
        return {"classification_text": _text_from_response(data), "raw": data}

    async def draft(self, *, model: str, instruction: str, facts: str | None = None, jurisdiction: str = "MY") -> dict[str, Any]:
        prompt = f"Draft a legal document for jurisdiction {jurisdiction}. Instruction: {instruction}\n\nFacts:\n{facts or 'N/A'}"
        data = await self.client.responses({"model": model, "input": prompt})
        return {"draft": _text_from_response(data), "raw": data}

    async def extract(self, *, model: str, text: str, schema: dict[str, Any] | None = None) -> dict[str, Any]:
        schema_text = str(schema) if schema else "parties, dates, amounts, obligations, governing_law, jurisdiction"
        prompt = f"Extract structured legal information as JSON. Fields: {schema_text}\n\nText:\n{text}"
        data = await self.client.responses({"model": model, "input": prompt, "text": {"format": {"type": "json_object"}}})
        return {"extraction_text": _text_from_response(data), "raw": data}

    async def qa(self, *, model: str, question: str, document_text: str) -> dict[str, Any]:
        prompt = f"Answer the question using only the document. If unsupported, say insufficient evidence.\n\nQuestion: {question}\n\nDocument:\n{document_text}"
        data = await self.client.responses({"model": model, "input": prompt})
        return {"answer": _text_from_response(data), "raw": data}
