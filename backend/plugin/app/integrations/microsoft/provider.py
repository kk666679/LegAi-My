from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.base import IntegrationProvider
from app.integrations.microsoft.calendar import MicrosoftCalendarService
from app.integrations.microsoft.client import MicrosoftGraphClient
from app.integrations.microsoft.oauth import (
    build_authorize_url,
    exchange_code,
    fetch_profile,
    resolve_scopes,
)
from app.integrations.microsoft.onedrive import OneDriveService
from app.integrations.microsoft.outlook import OutlookService
from app.integrations.oauth_state import sign_state, verify_state
from app.integrations.service import IntegrationService
from app.models.integration import OrganizationIntegration


class Microsoft365Provider(IntegrationProvider):
    provider_id = "microsoft"
    display_name = "Microsoft 365"
    kind = "oauth"
    capabilities = ["outlook", "onedrive", "calendar", "oauth"]

    def _redirect_uri(self) -> str:
        settings = get_settings()
        return settings.microsoft_redirect_uri or f"{settings.backend_public_url.rstrip('/')}/api/v1/integrations/microsoft/callback"

    async def connect(self, session: AsyncSession, *, org_id, user: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        org = await svc.resolve_org(user)
        await svc.require_org_admin(org, user)
        if str(org.id) != str(org_id):
            raise HTTPException(status_code=403, detail="Organization mismatch")
        requested_scopes = payload.get("scopes") if isinstance(payload.get("scopes"), list) else None
        scopes = resolve_scopes(requested_scopes)
        state = sign_state({"provider": "microsoft", "org_id": str(org.id), "user_id": str(user.get("id")), "scopes": scopes})
        auth_url, code_verifier = build_authorize_url(state=state, scopes=scopes, redirect_uri=self._redirect_uri())
        integration = await svc.get_or_create_integration(org_id=org.id, provider=self.provider_id, display_name=self.display_name)
        integration.status = "pending"
        config = dict(integration.config or {})
        pending = dict(config.get("oauth_pending") or {})
        pending[state] = {"code_verifier": code_verifier, "scopes": scopes, "created_at": datetime.now(UTC).isoformat()}
        config["oauth_pending"] = dict(list(pending.items())[-5:])
        config["requested_scopes"] = scopes
        integration.config = config
        await svc.audit(organization_id=org.id, integration_id=integration.id, provider=self.provider_id, action="connect_started", actor_id=str(user.get("id")), status="ok", details={"scopes": scopes})
        await session.commit()
        return {"authorizationUrl": auth_url, "provider": self.provider_id, "scopes": scopes}

    async def callback(self, session: AsyncSession, *, state: str, code: str | None, error: str | None, user: dict[str, Any] | None) -> dict[str, Any]:
        payload = verify_state(state)
        if payload.get("provider") != self.provider_id:
            raise HTTPException(status_code=400, detail="OAuth state provider mismatch")
        svc = IntegrationService(session)
        integration = await svc.get_integration_or_404(org_id=payload.get("org_id"), provider=self.provider_id)
        config = dict(integration.config or {})
        pending = dict(config.get("oauth_pending") or {})
        entry = pending.pop(state, None)
        config["oauth_pending"] = pending
        integration.config = config

        if error:
            integration.status = "error"
            integration.last_error = f"OAuth error: {error}"
            await session.commit()
            return {"ok": False, "provider": self.provider_id, "error": error}
        if not code or not entry:
            integration.status = "error"
            integration.last_error = "Missing authorization code or pending OAuth state"
            await session.commit()
            raise HTTPException(status_code=400, detail="Missing authorization code or pending OAuth state")

        scopes = list(entry.get("scopes") or [])
        token_payload = await exchange_code(code=code, redirect_uri=self._redirect_uri(), code_verifier=str(entry["code_verifier"]), scopes=scopes)
        access_token = str(token_payload.get("access_token") or "")
        if not access_token:
            raise HTTPException(status_code=400, detail="Microsoft token exchange returned no access token")
        profile = await fetch_profile(access_token)
        granted = str(token_payload.get("scope") or " ".join(scopes)).split()
        expires_at = datetime.now(UTC) + timedelta(seconds=int(token_payload.get("expires_in") or 3600))

        await svc.upsert_credential(
            integration=integration,
            credential_type="oauth_tokens",
            payload={
                "access_token": access_token,
                "refresh_token": token_payload.get("refresh_token"),
                "token_type": token_payload.get("token_type", "Bearer"),
                "scope": " ".join(granted),
                "id_token": token_payload.get("id_token"),
            },
            token_expires_at=expires_at,
        )
        await svc.set_permissions(integration, granted)
        email = profile.get("mail") or profile.get("userPrincipalName")
        name = profile.get("displayName") or email
        await svc.upsert_account(
            integration=integration,
            external_account_id=str(profile.get("id") or email or "microsoft-user"),
            external_email=email,
            external_name=name,
            profile=profile,
            is_primary=True,
        )
        integration.status = "connected"
        integration.last_connected_at = datetime.now(UTC)
        integration.last_error = None
        config = dict(integration.config or {})
        config["account_email"] = email
        config["account_name"] = name
        integration.config = config
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="connected", actor_id=payload.get("user_id"), status="ok", details={"email": email, "scopes": granted})
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "account": {"email": email, "name": name}}

    async def _client(self, session: AsyncSession, integration: OrganizationIntegration) -> MicrosoftGraphClient:
        return MicrosoftGraphClient(session, integration)

    async def configure(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        org = await svc.resolve_org(user)
        await svc.require_org_admin(org, user)
        config = dict(integration.config or {})
        for key in ("syncEnabled", "mailSyncEnabled", "oneDriveSyncEnabled", "calendarSyncEnabled", "defaultCalendarId", "defaultDriveFolderId"):
            if key in payload:
                config[key] = payload[key]
        integration.config = config
        await svc.audit(organization_id=org.id, integration_id=integration.id, provider=self.provider_id, action="configured", actor_id=str(user.get("id")), details={"keys": list(payload.keys())})
        await session.commit()
        return {"ok": True, "config": config}

    async def test_connection(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        client = await self._client(session, integration)
        profile = await OutlookService(client).profile()
        integration.last_tested_at = datetime.now(UTC)
        integration.last_error = None
        integration.status = "connected"
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="test_connection", actor_id=str(user.get("id")), details={"mail": profile.get("mail") or profile.get("userPrincipalName")})
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "profile": profile}

    async def sync(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        job = await svc.create_sync_job(integration=integration, actor_id=str(user.get("id")), job_type="manual_sync", payload=payload)
        await svc.mark_job_running(job)
        try:
            client = await self._client(session, integration)
            results: dict[str, Any] = {}
            if payload.get("mail") or payload.get("all", True):
                outlook = OutlookService(client)
                results["profile"] = await outlook.profile()
                results["messages"] = await outlook.list_messages(top=int(payload.get("maxResults") or 10))
            if payload.get("onedrive") or payload.get("all", False):
                results["oneDrive"] = await OneDriveService(client).list_items()
            if payload.get("calendar") or payload.get("all", False):
                results["calendar"] = await MicrosoftCalendarService(client).list_calendars()
            integration.last_synced_at = datetime.now(UTC)
            integration.last_error = None
            integration.status = "connected"
            await svc.mark_job_done(job, ok=True, result=results)
            await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="sync", actor_id=str(user.get("id")), details={"jobId": str(job.id)})
            await session.commit()
            return {"ok": True, "jobId": str(job.id), "result": results}
        except Exception as err:
            integration.last_error = IntegrationService(session).safe_error(err)
            await svc.mark_job_done(job, ok=False, error=str(err))
            await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="sync", actor_id=str(user.get("id")), status="error", details={"jobId": str(job.id), "error": str(err)[:500]})
            await session.commit()
            raise

    async def disconnect(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        cred = await svc.get_active_credential(integration, "oauth_tokens")
        if cred is not None:
            cred.revoked_at = datetime.now(UTC)
        integration.status = "disconnected"
        integration.granted_scopes = []
        integration.last_error = None
        config = dict(integration.config or {})
        config.pop("oauth_pending", None)
        integration.config = config
        await svc.set_permissions(integration, [])
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="disconnected", actor_id=str(user.get("id")))
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "status": "disconnected"}

    async def status(self, session: AsyncSession, *, integration: OrganizationIntegration | None) -> dict[str, Any]:
        if integration is None:
            return {"provider": self.provider_id, "connected": False, "status": "disconnected", "capabilities": self.capabilities}
        account = await IntegrationService(session).primary_account(integration)
        return {
            "provider": self.provider_id,
            "connected": integration.status == "connected",
            "status": integration.status,
            "displayName": integration.display_name,
            "account": {
                "email": account.external_email if account else None,
                "name": account.external_name if account else None,
                "id": account.external_account_id if account else None,
            } if account else None,
            "grantedScopes": integration.granted_scopes or [],
            "config": {k: v for k, v in (integration.config or {}).items() if k != "oauth_pending"},
            "lastConnectedAt": integration.last_connected_at.isoformat() if integration.last_connected_at else None,
            "lastSyncedAt": integration.last_synced_at.isoformat() if integration.last_synced_at else None,
            "lastTestedAt": integration.last_tested_at.isoformat() if integration.last_tested_at else None,
            "lastError": integration.last_error,
            "capabilities": self.capabilities,
        }
