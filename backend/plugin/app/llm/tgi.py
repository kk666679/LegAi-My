from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.logging import get_logger

log = get_logger(__name__)

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


class LLMError(RuntimeError):
    """Base error for LLM client failures."""


class LLMUnavailableError(LLMError):
    """Raised when the configured LLM endpoint is unavailable."""


class LLMResponseFormatError(LLMError):
    """Raised when the model response cannot be parsed into the expected format."""


@dataclass(frozen=True)
class LLMModelInfo:
    base_url: str
    model_name: str
    timeout: float


class TGIClient:
    """OpenAI-compatible chat client for TGI/vLLM/MLX/Ollama-compatible endpoints."""

    def __init__(
        self,
        *,
        base_url: str,
        model_name: str,
        timeout: float = 120.0,
        max_retries: int = 3,
        api_key: str | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.timeout = timeout
        self.max_retries = max(1, int(max_retries))
        self.api_key = api_key
        self.info = LLMModelInfo(base_url=self.base_url, model_name=self.model_name, timeout=self.timeout)

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.model_name)

    def _headers(self) -> dict[str, str]:
        if self.api_key:
            return {"Authorization": f"Bearer {self.api_key}"}
        return {}

    async def health(self) -> dict[str, Any]:
        """Best-effort health probe; does not raise for normal unavailability."""
        if not self.configured:
            return {"ok": False, "reason": "not_configured", "base_url": self.base_url}
        url = f"{self.base_url}/models"
        try:
            async with httpx.AsyncClient(timeout=min(self.timeout, 5.0), headers=self._headers()) as client:
                resp = await client.get(url)
            ok = resp.status_code < 500
            return {"ok": ok, "status_code": resp.status_code, "base_url": self.base_url}
        except Exception as exc:
            return {"ok": False, "reason": str(exc), "base_url": self.base_url}

    def _retry(self):
        return retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(min=1, max=8),
            reraise=True,
        )

    async def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        temperature: float = 0.2,
        max_tokens: int = 1024,
        response_format: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self.configured:
            raise LLMUnavailableError("LLM client is not configured")
        url = f"{self.base_url}/chat/completions"
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            payload["response_format"] = response_format

        @self._retry()
        async def _post() -> dict[str, Any]:
            try:
                async with httpx.AsyncClient(timeout=self.timeout, headers=self._headers()) as client:
                    resp = await client.post(url, json=payload)
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPStatusError as exc:
                body = exc.response.text[:500]
                log.warning("llm_http_error", status=exc.response.status_code, body=body, model=self.model_name)
                raise LLMError(f"LLM HTTP {exc.response.status_code}: {body}") from exc
            except httpx.RequestError as exc:
                log.warning("llm_request_error", error=str(exc), model=self.model_name)
                raise LLMUnavailableError(f"LLM request failed: {exc}") from exc

        data = await _post()
        if not isinstance(data, dict):
            raise LLMError("LLM returned non-object response")
        return data

    @staticmethod
    def extract_json(content: str) -> dict[str, Any]:
        text = (content or "").strip()
        if not text:
            raise LLMResponseFormatError("Model returned empty content")
        # Direct JSON
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
        # Fenced JSON
        for match in _CODE_FENCE_RE.finditer(text):
            candidate = match.group(1).strip()
            try:
                parsed = json.loads(candidate)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                continue
        # Best-effort object slice
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            try:
                parsed = json.loads(text[start : end + 1])
                if isinstance(parsed, dict):
                    return parsed
            except Exception as exc:
                raise LLMResponseFormatError(f"Model returned invalid JSON: {exc}") from exc
        raise LLMResponseFormatError(f"Model did not return JSON: {text[:500]}")

    async def json_chat(
        self,
        *,
        system: str,
        messages: list[dict[str, Any]],
        schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        schema_hint = ""
        if schema:
            schema_hint = (
                "\nReturn ONLY valid JSON matching this schema (no markdown):\n"
                + json.dumps(schema, ensure_ascii=False)
            )
        full_messages = [{"role": "system", "content": system + schema_hint}, *messages]
        data = await self.chat(
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"} if schema else None,
        )
        content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        parsed = self.extract_json(content)
        parsed["_raw"] = content
        parsed["_usage"] = data.get("usage", {})
        parsed["_model"] = data.get("model", self.model_name)
        return parsed


class LLMRouter:
    """Routes logical roles to configured LLM clients with safe fallback."""

    ROLE_MAP: dict[str, str] = {
        "small": "small",
        "bolt": "small",
        "triage": "small",
        "extraction": "small",
        "summary": "small",
        "large": "large",
        "reasoning": "large",
        "draft": "large",
        "analysis": "large",
    }

    def __init__(self, *, small: TGIClient, large: TGIClient):
        self.small = small
        self.large = large

    def for_role(self, role: str) -> TGIClient:
        selected = self.ROLE_MAP.get((role or "").lower(), "large")
        client = self.small if selected == "small" else self.large
        if client.configured:
            return client
        # Fallback to any configured client; caller decides fail-closed behavior.
        if self.large.configured:
            return self.large
        return self.small

    def describe(self) -> dict[str, Any]:
        return {
            "small": {
                "configured": self.small.configured,
                "has_api_key": bool(self.small.api_key),
                **self.small.info.__dict__,
            },
            "large": {
                "configured": self.large.configured,
                "has_api_key": bool(self.large.api_key),
                **self.large.info.__dict__,
            },
            "role_map": dict(self.ROLE_MAP),
        }
