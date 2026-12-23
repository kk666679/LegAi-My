from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any

from fastapi import HTTPException

from app.core.config import get_settings


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _ub64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def sign_state(payload: dict[str, Any], *, ttl_seconds: int = 600) -> str:
    settings = get_settings()
    secret = (settings.integration_encryption_key or settings.app_secret_key).encode("utf-8")
    body = dict(payload)
    body["iat"] = int(time.time())
    body["exp"] = int(time.time()) + ttl_seconds
    body["nonce"] = base64.urlsafe_b64encode(os.urandom(18)).decode("ascii").rstrip("=")
    raw = json.dumps(body, separators=(",", ":"), default=str).encode("utf-8")
    sig = hmac.new(secret, raw, hashlib.sha256).digest()
    return f"{_b64(raw)}.{_b64(sig)}"


def verify_state(state: str) -> dict[str, Any]:
    settings = get_settings()
    secret = (settings.integration_encryption_key or settings.app_secret_key).encode("utf-8")
    try:
        raw_b64, sig_b64 = state.split(".", 1)
        raw = _ub64(raw_b64)
        sig = _ub64(sig_b64)
    except Exception as err:
        raise HTTPException(status_code=400, detail="Invalid OAuth state") from err
    expected = hmac.new(secret, raw, hashlib.sha256).digest()
    if not hmac.compare_digest(sig, expected):
        raise HTTPException(status_code=400, detail="Invalid OAuth state signature")
    payload = json.loads(raw.decode("utf-8"))
    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=400, detail="OAuth state expired")
    return payload
