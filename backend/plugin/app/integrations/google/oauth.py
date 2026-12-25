from __future__ import annotations

import base64
import hashlib
import os
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException

from app.core.config import get_settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_REVOKE_URL = "https://oauth2.googleapis.com/revoke"

# Minimal per-feature scopes; caller requests only needed set.
GOOGLE_SCOPE_GROUPS: dict[str, list[str]] = {
    "profile": ["openid", "email", "profile"],
    "gmail_read": ["https://www.googleapis.com/auth/gmail.readonly"],
    "gmail_send": ["https://www.googleapis.com/auth/gmail.send"],
    "gmail_compose": ["https://www.googleapis.com/auth/gmail.compose"],
    "gmail_metadata": ["https://www.googleapis.com/auth/gmail.metadata"],
    "drive_read": ["https://www.googleapis.com/auth/drive.readonly"],
    "drive_file": ["https://www.googleapis.com/auth/drive.file"],
    "calendar": ["https://www.googleapis.com/auth/calendar.events"],
    "calendar_read": ["https://www.googleapis.com/auth/calendar.readonly"],
}


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def make_pkce() -> tuple[str, str]:
    verifier = _b64url(os.urandom(40))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def resolve_scopes(requested: list[str] | None) -> list[str]:
    scopes: list[str] = []
    for name in (requested or ["profile", "gmail_read", "drive_read", "calendar_read"]):
        scopes.extend(GOOGLE_SCOPE_GROUPS.get(name, [name]))
    # dedupe preserving order
    seen: set[str] = set()
    out: list[str] = []
    for s in scopes:
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def build_authorize_url(*, state: str, scopes: list[str], redirect_uri: str) -> tuple[str, str]:
    settings = get_settings()
    if not settings.google_client_id:
        raise HTTPException(status_code=400, detail="GOOGLE_CLIENT_ID is not configured")
    verifier, challenge = make_pkce()
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(scopes),
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}", verifier


async def exchange_code(*, code: str, redirect_uri: str, code_verifier: str) -> dict[str, Any]:
    settings = get_settings()
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(status_code=400, detail="Google OAuth client is not configured")
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "code": code,
                "code_verifier": code_verifier,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
            headers={"Accept": "application/json"},
        )
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Google token exchange failed: {resp.text[:500]}")
    return resp.json()


async def refresh_access_token(*, refresh_token: str) -> dict[str, Any]:
    settings = get_settings()
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(status_code=400, detail="Google OAuth client is not configured")
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            headers={"Accept": "application/json"},
        )
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Google token refresh failed: {resp.text[:500]}")
    return resp.json()


async def fetch_userinfo(access_token: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"})
    if resp.status_code >= 400:
        raise HTTPException(status_code=400, detail=f"Google userinfo failed: {resp.text[:500]}")
    return resp.json()


async def revoke_token(token: str) -> None:
    async with httpx.AsyncClient(timeout=20.0) as client:
        await client.post(GOOGLE_REVOKE_URL, params={"token": token}, headers={"Content-Type": "application/x-www-form-urlencoded"})
