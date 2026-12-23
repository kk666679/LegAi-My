from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.google.oauth import refresh_access_token
from app.integrations.service import IntegrationService
from app.models.integration import OrganizationIntegration


class GoogleAPIClient:
    def __init__(self, session: AsyncSession, integration: OrganizationIntegration):
        self.session = session
        self.integration = integration
        self.svc = IntegrationService(session)

    async def _get_tokens(self) -> dict[str, Any]:
        cred = await self.svc.get_active_credential(self.integration, "oauth_tokens")
        if cred is None:
            raise HTTPException(status_code=400, detail="Google account is not connected")
        payload = await self.svc.decrypt_credential(cred)
        return {"cred": cred, "payload": payload}

    async def ensure_access_token(self) -> str:
        data = await self._get_tokens()
        cred = data["cred"]
        payload = data["payload"]
        access_token = str(payload.get("access_token") or "")
        refresh_token = str(payload.get("refresh_token") or "")
        expires_at = cred.token_expires_at
        if access_token and expires_at and expires_at > datetime.now(UTC) + timedelta(seconds=60):
            return access_token
        if not refresh_token:
            if access_token:
                return access_token
            raise HTTPException(status_code=400, detail="Google refresh token missing; reconnect required")
        refreshed = await refresh_access_token(refresh_token=refresh_token)
        payload["access_token"] = refreshed.get("access_token") or access_token
        # Google may omit refresh_token on refresh.
        if refreshed.get("refresh_token"):
            payload["refresh_token"] = refreshed["refresh_token"]
        payload["token_type"] = refreshed.get("token_type", payload.get("token_type"))
        payload["scope"] = refreshed.get("scope", payload.get("scope"))
        expires_in = int(refreshed.get("expires_in") or 3600)
        new_expiry = datetime.now(UTC) + timedelta(seconds=expires_in)
        # store by upserting (revokes old)
        await self.svc.upsert_credential(
            integration=self.integration,
            credential_type="oauth_tokens",
            payload=payload,
            token_expires_at=new_expiry,
        )
        await self.session.flush()
        return str(payload["access_token"])

    async def request(self, method: str, url: str, *, params: dict[str, Any] | None = None, json_body: dict[str, Any] | None = None, data: Any = None, headers: dict[str, str] | None = None) -> httpx.Response:
        token = await self.ensure_access_token()
        req_headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
        if headers:
            req_headers.update(headers)
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.request(method, url, params=params, json=json_body, data=data, headers=req_headers)
        return resp

    async def get_json(self, url: str, *, params: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = await self.request("GET", url, params=params)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google API error: {resp.text[:500]}")
        return resp.json()
