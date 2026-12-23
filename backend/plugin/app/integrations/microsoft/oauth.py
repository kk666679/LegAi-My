from __future__ import annotations

import base64
import hashlib
import os
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException

from app.core.config import get_settings

GRAPH_BASE = "https://graph.microsoft.com/v1.0"

MS_SCOPE_GROUPS: dict[str, list[str]] = {
    "profile": ["openid", "profile", "email", "offline_access", "User.Read"],
    "mail_read": ["Mail.Read"],
    "mail_send": ["Mail.Send"],
    "mail_readwrite": ["Mail.ReadWrite"],
    "files_read": ["Files.Read"],
    "files_readwrite": ["Files.ReadWrite"],
    "calendar": ["Calendars.ReadWrite"],
    "calendar_read": ["Calendars.Read"],
}


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def make_pkce() -> tuple[str, str]:
    verifier = _b64url(os.urandom(40))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def resolve_scopes(requested: list[str] | None) -> list[str]:
    scopes: list[str] = []
    for name in (requested or ["profile", "mail_read", "files_read", "calendar_read"]):
        scopes.extend(MS_SCOPE_GROUPS.get(name, [name]))
    seen: set[str] = set()
    out: list[str] = []
    for s in scopes:
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _authority() -> str:
    settings = get_settings()
    tenant = settings.microsoft_tenant_id or "common"
    return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0"


def build_authorize_url(*, state: str, scopes: list[str], redirect_uri: str) -> tuple[str, str]:
    settings = get_settings()
    if not settings.microsoft_client_id:
        raise HTTPException(status_code=400, detail="MICROSOFT_CLIENT_ID is not configured")
    verifier, challenge = make_pkce()
    params = {
        "client_id": settings.microsoft_client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "response_mode": "query",
        "scope": " ".join(scopes),
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return f"{_authority()}/authorize?{urlencode(params)}", verifier


async def exchange_code(*, code: str, redirect_uri: str, code_verifier: str, scopes: list[str]) -> dict[str, Any]:
    settings = get_settings()
    if not settings.microsoft_client_id:
        raise HTTPException(status_code=400, detail="Microsoft OAuth client is not configured")
    data = {
        "client_id": settings.microsoft_client_id,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "code_verifier": code_verifier,
        "scope": " ".join(scopes),
    }
    # client_secret optional for public clients; include when configured
    if settings.microsoft_client_secret:
        data["client_secret"] = settings.microsoft_client_secret
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{_authority()}/token", data=data, headers={"Accept": "application/json"})
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Microsoft token exchange failed: {resp.text[:500]}")
    return resp.json()


async def refresh_access_token(*, refresh_token: str, scopes: list[str]) -> dict[str, Any]:
    settings = get_settings()
    if not settings.microsoft_client_id:
        raise HTTPException(status_code=400, detail="Microsoft OAuth client is not configured")
    data = {
        "client_id": settings.microsoft_client_id,
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "scope": " ".join(scopes),
    }
    if settings.microsoft_client_secret:
        data["client_secret"] = settings.microsoft_client_secret
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{_authority()}/token", data=data, headers={"Accept": "application/json"})
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Microsoft token refresh failed: {resp.text[:500]}")
    return resp.json()


async def fetch_profile(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(f"{GRAPH_BASE}/me", headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"})
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Microsoft profile failed: {resp.text[:500]}")
    return resp.json()
