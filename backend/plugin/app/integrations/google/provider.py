from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.base import IntegrationProvider
from app.integrations.google.calendar import GoogleCalendarService
from app.integrations.google.client import GoogleAPIClient
from app.integrations.google.drive import GoogleDriveService
from app.integrations.google.gmail import GmailService
from app.integrations.google.oauth import (
    build_authorize_url,
    exchange_code,
    fetch_userinfo,
    resolve_scopes,
    revoke_token,
)
from app.integrations.oauth_state import sign_state, verify_state
from app.integrations.service import IntegrationService
from app.models.integration import OrganizationIntegration


class GoogleWorkspaceProvider(IntegrationProvider):
    provider_id = "google"
    display_name = "Google Workspace"
    kind = "oauth"
    capabilities = ["gmail", "drive", "calendar", "oauth"]

    def _redirect_uri(self) -> str:
        settings = get_settings()
        return settings.google_redirect_uri or f"{settings.backend_public_url.rstrip('/')}/api/v1/integrations/google/callback"

    async def connect(self, session: AsyncSession, *, org_id, user: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        org = await svc.resolve_org(user)
        await svc.require_org_admin(org, user)
        if str(org.id) != str(org_id):
            raise HTTPException(status_code=403, detail="Organization mismatch")
        requested_scopes = payload.get("scopes") if isinstance(payload.get("scopes"), list) else None
        scopes = resolve_scopes(requested_scopes)
        state = sign_state({"provider": "google", "org_id": str(org.id), "user_id": str(user.get("id")), "scopes": scopes})
        auth_url, code_verifier = build_authorize_url(state=state, scopes=scopes, redirect_uri=self._redirect_uri())
        integration = await svc.get_or_create_integration(org_id=org.id, provider=self.provider_id, display_name=self.display_name)
        integration.status = "pending"
        config = dict(integration.config or {})
        pending = dict(config.get("oauth_pending") or {})
        pending[state] = {"code_verifier": code_verifier, "scopes": scopes, "created_at": datetime.now(UTC).isoformat()}
        # keep only recent states
        config["oauth_pending"] = dict(list(pending.items())[-5:])
        config["requested_scopes"] = scopes
        integration.config = config
        await svc.audit(
            organization_id=org.id,
            integration_id=integration.id,
            provider=self.provider_id,
            action="connect_started",
            actor_id=str(user.get("id")),
            status="ok",
            details={"scopes": scopes, "redirect_uri": self._redirect_uri()},
        )
        await session.commit()
        return {"authorizationUrl": auth_url, "provider": self.provider_id, "scopes": scopes}

    async def callback(self, session: AsyncSession, *, state: str, code: str | None, error: str | None, user: dict[str, Any] | None) -> dict[str, Any]:
        payload = verify_state(state)
        if payload.get("provider") != self.provider_id:
            raise HTTPException(status_code=400, detail="OAuth state provider mismatch")
        org_id = payload.get("org_id")
        svc = IntegrationService(session)
        integration = await svc.get_integration_or_404(org_id=org_id, provider=self.provider_id)
        config = dict(integration.config or {})
        pending = dict(config.get("oauth_pending") or {})
        entry = pending.pop(state, None)
        config["oauth_pending"] = pending
        integration.config = config

        if error:
            integration.status = "error"
            integration.last_error = f"OAuth error: {error}"
            await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="connect_callback", actor_id=payload.get("user_id"), status="error", details={"error": error})
            await session.commit()
            return {"ok": False, "provider": self.provider_id, "error": error}

        if not code or not entry:
            integration.status = "error"
            integration.last_error = "Missing authorization code or pending OAuth state"
            await session.commit()
            raise HTTPException(status_code=400, detail="Missing authorization code or pending OAuth state")

        token_payload = await exchange_code(code=code, redirect_uri=self._redirect_uri(), code_verifier=str(entry["code_verifier"]))
        access_token = str(token_payload.get("access_token") or "")
        if not access_token:
            raise HTTPException(status_code=400, detail="Google token exchange returned no access token")
        userinfo = await fetch_userinfo(access_token)
        scopes = str(token_payload.get("scope") or " ".join(entry.get("scopes") or [])).split()
        expires_in = int(token_payload.get("expires_in") or 3600)
        expires_at = datetime.now(UTC) + timedelta(seconds=expires_in)

        await svc.upsert_credential(
            integration=integration,
            credential_type="oauth_tokens",
            payload={
                "access_token": access_token,
                "refresh_token": token_payload.get("refresh_token"),
                "token_type": token_payload.get("token_type", "Bearer"),
                "scope": " ".join(scopes),
                "id_token": token_payload.get("id_token"),
            },
            token_expires_at=expires_at,
        )
        await svc.set_permissions(integration, scopes)
        await svc.upsert_account(
            integration=integration,
            external_account_id=str(userinfo.get("sub") or userinfo.get("email") or "google-user"),
            external_email=userinfo.get("email"),
            external_name=userinfo.get("name") or userinfo.get("email"),
            profile=userinfo,
            is_primary=True,
        )
        integration.status = "connected"
        integration.last_connected_at = datetime.now(UTC)
        integration.last_error = None
        config = dict(integration.config or {})
        config["account_email"] = userinfo.get("email")
        config["account_name"] = userinfo.get("name")
        integration.config = config
        await svc.audit(
            organization_id=integration.organization_id,
            integration_id=integration.id,
            provider=self.provider_id,
            action="connected",
            actor_id=payload.get("user_id"),
            status="ok",
            details={"email": userinfo.get("email"), "scopes": scopes},
        )
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "account": {"email": userinfo.get("email"), "name": userinfo.get("name")}}

    async def _client(self, session: AsyncSession, integration: OrganizationIntegration) -> GoogleAPIClient:
        return GoogleAPIClient(session, integration)

    async def configure(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        org = await svc.resolve_org(user)
        await svc.require_org_admin(org, user)
        config = dict(integration.config or {})
        # only allow non-secret config
        for key in ("syncEnabled", "gmailSyncEnabled", "driveSyncEnabled", "calendarSyncEnabled", "defaultCalendarId", "defaultDriveFolderId", "gmailLabelIds"):
            if key in payload:
                config[key] = payload[key]
        integration.config = config
        await svc.audit(organization_id=org.id, integration_id=integration.id, provider=self.provider_id, action="configured", actor_id=str(user.get("id")), details={"keys": list(payload.keys())})
        await session.commit()
        return {"ok": True, "config": config}

    async def test_connection(self, session: AsyncSession, *, integration: OrganizationIntegration, user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        client = await self._client(session, integration)
        gmail = GmailService(client)
        profile = await gmail.profile()
        integration.last_tested_at = datetime.now(UTC)
        integration.last_error = None
        integration.status = "connected"
        await svc.audit(organization_id=integration.organization_id, integration_id=integration.id, provider=self.provider_id, action="test_connection", actor_id=str(user.get("id")), details={"emailAddress": profile.get("emailAddress")})
        await session.commit()
        return {"ok": True, "provider": self.provider_id, "gmailProfile": profile}

    async def sync(self, session: AsyncSession, *, integration: OrganizationIntegration, payload: dict[str, Any], user: dict[str, Any]) -> dict[str, Any]:
        svc = IntegrationService(session)
        job = await svc.create_sync_job(integration=integration, actor_id=str(user.get("id")), job_type="manual_sync", payload=payload)
        await svc.mark_job_running(job)
        try:
            client = await self._client(session, integration)
            results: dict[str, Any] = {}
            if payload.get("gmail") or payload.get("all", True):
                gmail = GmailService(client)
                results["gmailProfile"] = await gmail.profile()
                results["gmailMessages"] = await gmail.list_messages(max_results=int(payload.get("maxResults") or 10))
            if payload.get("drive") or payload.get("all", False):
                drive = GoogleDriveService(client)
                results["driveFiles"] = await drive.list_files(page_size=int(payload.get("maxResults") or 10))
            if payload.get("calendar") or payload.get("all", False):
                cal = GoogleCalendarService(client)
                results["calendars"] = await cal.list_calendars()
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
            payload = await svc.decrypt_credential(cred)
            token = payload.get("refresh_token") or payload.get("access_token")
            if token:
                try:
                    await revoke_token(str(token))
                except Exception:
                    # still revoke locally
                    pass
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
