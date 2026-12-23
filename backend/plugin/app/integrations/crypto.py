from __future__ import annotations

import base64
import hashlib
import json
import os
from typing import Any

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings


class CredentialEncryptionService:
    """Encrypts integration secrets at rest using AES-256-GCM.

    Key is derived from INTEGRATION_ENCRYPTION_KEY/ENCRYPTION_KEY.
    For production, provide a 32-byte key from a managed KMS/envelope system.
    """

    VERSION = "v1"

    def __init__(self) -> None:
        settings = get_settings()
        raw = settings.integration_encryption_key or settings.app_secret_key
        if not raw:
            raise RuntimeError("No integration encryption key configured")
        # Accept raw 32-byte base64/hex or derive via SHA-256.
        key_bytes: bytes | None = None
        s = raw.strip()
        try:
            if len(s) == 64 and all(c in "0123456789abcdefABCDEF" for c in s):
                key_bytes = bytes.fromhex(s)
            else:
                decoded = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
                if len(decoded) == 32:
                    key_bytes = decoded
        except Exception:
            key_bytes = None
        if key_bytes is None:
            key_bytes = hashlib.sha256(s.encode("utf-8")).digest()
        if len(key_bytes) != 32:
            raise RuntimeError("Integration encryption key must resolve to 32 bytes")
        self._key = key_bytes
        self.key_id = hashlib.sha256(self._key).hexdigest()[:16]

    def encrypt(self, payload: dict[str, Any]) -> str:
        aes = AESGCM(self._key)
        nonce = os.urandom(12)
        plaintext = json.dumps(payload, separators=(",", ":"), default=str).encode("utf-8")
        ciphertext = aes.encrypt(nonce, plaintext, None)
        envelope = {
            "v": self.VERSION,
            "kid": self.key_id,
            "n": base64.urlsafe_b64encode(nonce).decode("ascii").rstrip("="),
            "c": base64.urlsafe_b64encode(ciphertext).decode("ascii").rstrip("="),
        }
        return base64.urlsafe_b64encode(json.dumps(envelope, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")

    def decrypt(self, encoded: str) -> dict[str, Any]:
        padded = encoded + "=" * (-len(encoded) % 4)
        envelope = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        if envelope.get("v") != self.VERSION:
            raise ValueError("Unsupported credential envelope version")
        nonce = base64.urlsafe_b64decode(envelope["n"] + "=" * (-len(envelope["n"]) % 4))
        ciphertext = base64.urlsafe_b64decode(envelope["c"] + "=" * (-len(envelope["c"]) % 4))
        aes = AESGCM(self._key)
        plaintext = aes.decrypt(nonce, ciphertext, None)
        data = json.loads(plaintext.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid credential payload")
        return data
