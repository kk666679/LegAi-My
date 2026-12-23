from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.integration import OrganizationIntegration


class IntegrationProvider(ABC):
    provider_id: str
    display_name: str
    kind: str  # oauth | api_key
    capabilities: list[str] = []

    @abstractmethod
    async def connect(self, session: AsyncSession, *, org_id, user: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def callback(self, session: AsyncSession, *, state: str, code: str | None, error: str | None, user: dict[str, Any] | None) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def configure(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def test_connection(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def sync(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def disconnect(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def status(self, session: AsyncSession, *, integration: OrganizationIntegration | None) -> dict[str, Any]:
        raise NotImplementedError
