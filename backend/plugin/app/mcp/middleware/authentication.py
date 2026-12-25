from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.config import get_settings
from app.core.security import decode_access_token


@dataclass
class AuthContext:
    actor_id: str | None = None
    role: str = "anonymous"
    authenticated: bool = False
    claims: dict[str, Any] | None = None

    def as_user(self) -> dict[str, Any]:
        return {"id": self.actor_id, "role": self.role, "claims": self.claims or {}}


class AuthenticationMiddleware:
    """Extract and validate MCP auth context.

    Accepts:
    - Bearer/JWT token in `auth_token`/`token` (validated via app security settings)
    - explicit `claims` dict (trusted only in development)
    - explicit `actor_id`/`user_id` (development convenience)

    Production default: unauthenticated/invalid tokens do not produce an authenticated context.
    """

    async def authenticate(self, payload: dict[str, Any]) -> AuthContext:
        settings = get_settings()
        actor_id = payload.get("actor_id") or payload.get("user_id")
        token = payload.get("auth_token") or payload.get("token")
        raw_claims = payload.get("claims")
        claims: dict[str, Any] = raw_claims if isinstance(raw_claims, dict) else {}

        if token:
            try:
                decoded = decode_access_token(str(token), settings)
                claims = {**claims, **decoded}
                actor_id = actor_id or decoded.get("sub")
                role = str(decoded.get("role") or "user")
                return AuthContext(
                    actor_id=str(actor_id) if actor_id else None,
                    role=role,
                    authenticated=True,
                    claims=claims,
                )
            except Exception:
                # Invalid token: no authenticated context.
                return AuthContext(actor_id=None, role="anonymous", authenticated=False, claims={})

        if claims and settings.app_env == "development":
            actor_id = actor_id or claims.get("sub") or claims.get("id")
            role = str(claims.get("role") or "user")
            return AuthContext(actor_id=str(actor_id) if actor_id else None, role=role, authenticated=True, claims=claims)

        if settings.app_env == "development":
            role = str(claims.get("role") or ("dev" if not actor_id else "user"))
            return AuthContext(
                actor_id=str(actor_id) if actor_id else "00000000-0000-0000-0000-000000000001",
                role=role,
                authenticated=bool(actor_id or role == "dev"),
                claims=claims or None,
            )

        return AuthContext(actor_id=str(actor_id) if actor_id else None, role="anonymous", authenticated=False, claims=claims or None)
