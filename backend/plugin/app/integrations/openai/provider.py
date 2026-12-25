from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.base import IntegrationProvider
from app.integrations.openai.client import OpenAIClient
from app.integrations.openai.service import OpenAILegalService
from app.integrations.service import IntegrationService
from app.models.integration import OrganizationIntegration


class OpenAIProvider(IntegrationProvider):
    provider_id = "openai"
    display_name = "OpenAI"
    kind = "api_key"
    capabilities = ["summarize", "contract_analysis", "classification", "drafting", "extraction", "qa", "embeddings"]

    async def _client_for(self, session: AsyncSession, integration: OrganizationIntegration) -> OpenAIClient:
        svc = IntegrationService(session)
        cred = await svc.get_active_credential(integration, "api_key")
        if cred is None:
            raise HTTPException(status_code=400, detail="OpenAI API key is not configured")
        payload = await svc.decrypt_credential(cred)
        api_key = str(payload.get("api_key") or "")
        if not api_key:
            raise HTTPException(status_code=400, detail="OpenAI API key is missing")
        base_url = str((integration.config or {}).get("baseUrl") or "https://api.openai.com/v1")
        return OpenAIClient(api_key=api_key, base_url=base_url)

    async def connect(self, session: AsyncSession, *, org_id, user: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        # API-key providers connect via configure.
        return await self.configure(session, integration=await IntegrationService(session).get_or_create_integration(org_id=org_id, provider=self.provider_id, display_name=self.display_name), payload=payload, user=user)

    async def callback(self, session: AsyncSession, *, state: str, code: str | None, error: str | None, user: dict[str, Any] | None) -> dict[str, Any]:
        raise HTTPException(status_code=400, detail="OpenAI uses API key configuration, not OAuth callback")

    async def configure(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        org = await svc.resolve_org(user)
        await svc.require_org_admin(org, user)
        if integration.organization_id != org.id:
            integration = await svc.get_or_create_integration(org_id=org.id, provider=self.provider_id, display_name=self.display_name)

        api_key = str(payload.get("apiKey") or payload.get("api_key") or "").strip()
        if not api_key:
            # allow config-only update
            if not await svc.get_active_credential(integration, "api_key"):
                raise HTTPException(status_code=400, detail="apiKey is required")
        else:
            await svc.upsert_credential(integration=integration, credential_type="api_key", payload={"api_key": api_key})

        config = dict(integration.config or {})
        for key in ("defaultModel", "baseUrl", "allowedCapabilities", "maxOutputTokens", "temperature", "embeddingModel"):
            if key in payload:
                config[key] = payload[key]
        config.setdefault("defaultModel", "gpt-4.1-mini")
        config.setdefault("embeddingModel", "text-embedding-3-small")
        config.setdefault("allowedCapabilities", self.capabilities)
        integration.config = config
        integration.status = "connected" if await svc.get_active_credential(integration, "api_key") else "disconnected"
        integration.last_error = None
        integration.last_connected_at = integration.last_connected_at or datetime.now(UTC)
        await svc.audit(organization_id=org.id, integration_id=integration.id, provider=self.provider_id, action="configured", actor_id=str(user.get("id")), details={"hasApiKey": bool(api_key), "configKeys": [k for k in config.keys()]})
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "config": config, "status": integration.status}

    async def test_connection(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        client = await self._client_for(session, integration)
        result = await client.test_connection()
        integration.last_tested_at = datetime.now(UTC)
        integration.status = "connected"
        integration.last_error = None
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="test_connection", actor_id=str(user.get("id")), details={"modelCount": result.get("modelCount")})
        await session.commit()
        return {"ok": True, "provider": self.provider_id, **result}

    async def sync(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        # For API-key providers, "sync" refreshes model catalog / health.
        client = await self._client_for(session, integration)
        models = await client.list_models()
        config = dict(integration.config or {})
        config["availableModels"] = [m.get("id") for m in models[:100] if isinstance(m, dict) and m.get("id")]
        config["modelsSyncedAt"] = datetime.now(UTC).isoformat()
        integration.config = config
        integration.last_synced_at = datetime.now(UTC)
        integration.status = "connected"
        svc = IntegrationService(session)
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="sync", actor_id=str(user.get("id")), details={"modelCount": len(config["availableModels"])})
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "modelCount": len(config["availableModels"]), "models": config["availableModels"][:50]}

    async def disconnect(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        cred = await svc.get_active_credential(integration, "api_key")
        if cred is not None:
            cred.revoked_at = datetime.now(UTC)
        integration.status = "disconnected"
        integration.last_error = None
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="disconnected", actor_id=str(user.get("id")))
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "status": "disconnected"}

    async def status(self, session: AsyncSession, *, integration: OrganizationIntegration | None) -> dict[str, Any]:
        if integration is None:
            return {"provider": self.provider_id, "connected": False, "status": "disconnected", "capabilities": self.capabilities}
        config = dict(integration.config or {})
        has_key = bool(await IntegrationService(session).get_active_credential(integration, "api_key"))
        return {
            "provider": self.provider_id,
            "connected": has_key and integration.status == "connected",
            "status": integration.status if has_key else "disconnected",
            "displayName": integration.display_name,
            "config": {k: v for k, v in config.items() if k.lower() not in {"apikey", "api_key"}},
            "hasApiKey": has_key,
            "lastConnectedAt": integration.last_connected_at.isoformat() if integration.last_connected_at else None,
            "lastSyncedAt": integration.last_synced_at.isoformat() if integration.last_synced_at else None,
            "lastTestedAt": integration.last_tested_at.isoformat() if integration.last_tested_at else None,
            "lastError": integration.last_error,
            "capabilities": self.capabilities,
        }

    async def run_action(self, session: AsyncSession, *, integration: OrganizationIntegration, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        client = await self._client_for(session, integration)
        svc = OpenAILegalService(client)
        model = str(payload.get("model") or (integration.config or {}).get("defaultModel") or "gpt-4.1-mini")
        if action == "summarize":
            return await svc.summarize(model=model, text=str(payload.get("text") or ""), context=payload.get("context"))
        if action == "analyze_contract":
            return await svc.analyze_contract(model=model, text=str(payload.get("text") or ""))
        if action == "classify":
            return await svc.classify_document(model=model, text=str(payload.get("text") or ""))
        if action == "draft":
            return await svc.draft(model=model, instruction=str(payload.get("instruction") or ""), facts=payload.get("facts"), jurisdiction=str(payload.get("jurisdiction") or "MY"))
        if action == "extract":
            return await svc.extract(model=model, text=str(payload.get("text") or ""), schema=payload.get("schema"))
        if action == "qa":
            return await svc.qa(model=model, question=str(payload.get("question") or ""), document_text=str(payload.get("text") or payload.get("documentText") or ""))
        if action == "embeddings":
            return await client.embeddings(model=str(payload.get("embeddingModel") or (integration.config or {}).get("embeddingModel") or "text-embedding-3-small"), input_text=payload.get("input") or payload.get("text") or "")
        raise HTTPException(status_code=400, detail=f"Unsupported OpenAI action: {action}")
