from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import httpx
from fastapi import HTTPException


class AnthropicClient:
    def __init__(self, api_key: str, base_url: str = "https://api.anthropic.com/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }

    async def test_connection(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{self.base_url}/models", headers=self._headers())
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Anthropic connection test failed: {resp.text[:500]}")
        data = resp.json()
        models = data.get("data", []) if isinstance(data, dict) else []
        return {"ok": True, "modelCount": len(models), "models": [m.get("id") for m in models[:20] if isinstance(m, dict)]}

    async def list_models(self) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(f"{self.base_url}/models", headers=self._headers())
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Anthropic list models failed: {resp.text[:500]}")
        data = resp.json()
        items = data.get("data", []) if isinstance(data, dict) else []
        return [m for m in items if isinstance(m, dict)]

    async def messages(self, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(f"{self.base_url}/messages", headers=self._headers(), json=payload)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Anthropic request failed: {resp.text[:1000]}")
        return resp.json()

    async def messages_stream(self, payload: dict[str, Any]) -> AsyncIterator[bytes]:
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", f"{self.base_url}/messages", headers=self._headers(), json={**payload, "stream": True}) as resp:
                if resp.status_code >= 400:
                    body = await resp.aread()
                    raise HTTPException(status_code=resp.status_code, detail=f"Anthropic stream failed: {body[:1000].decode('utf-8', errors='ignore')}")
                async for chunk in resp.aiter_bytes():
                    yield chunk
