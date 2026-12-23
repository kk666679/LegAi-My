from __future__ import annotations

from fastapi import HTTPException

from app.integrations.base import IntegrationProvider


class IntegrationRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, IntegrationProvider] = {}

    def register(self, provider: IntegrationProvider) -> None:
        self._providers[provider.provider_id] = provider

    def get(self, provider_id: str) -> IntegrationProvider:
        provider = self._providers.get(provider_id)
        if provider is None:
            raise HTTPException(status_code=404, detail=f"Unsupported integration provider: {provider_id}")
        return provider

    def list(self) -> list[IntegrationProvider]:
        return list(self._providers.values())


registry = IntegrationRegistry()
