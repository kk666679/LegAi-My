from __future__ import annotations

import base64
from email.message import EmailMessage
from typing import Any

from fastapi import HTTPException

GMAIL_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


class GmailService:
    def __init__(self, client):
        self.client = client

    async def profile(self) -> dict[str, Any]:
        return await self.client.get_json(f"{GMAIL_BASE}/profile")

    async def list_messages(self, *, query: str | None = None, max_results: int = 20, page_token: str | None = None, label_ids: list[str] | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"maxResults": max(1, min(max_results, 100))}
        if query:
            params["q"] = query
        if page_token:
            params["pageToken"] = page_token
        if label_ids:
            params["labelIds"] = label_ids
        data = await self.client.get_json(f"{GMAIL_BASE}/messages", params=params)
        return {
            "messages": data.get("messages", []),
            "nextPageToken": data.get("nextPageToken"),
            "resultSizeEstimate": data.get("resultSizeEstimate", 0),
        }

    async def get_message(self, message_id: str, *, format: str = "full") -> dict[str, Any]:
        if format not in {"minimal", "full", "raw", "metadata"}:
            raise HTTPException(status_code=400, detail="Invalid Gmail format")
        return await self.client.get_json(f"{GMAIL_BASE}/messages/{message_id}", params={"format": format})

    async def get_attachment(self, message_id: str, attachment_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"{GMAIL_BASE}/messages/{message_id}/attachments/{attachment_id}")

    async def search(self, query: str, *, max_results: int = 20, page_token: str | None = None) -> dict[str, Any]:
        return await self.list_messages(query=query, max_results=max_results, page_token=page_token)

    async def create_draft(self, *, to: list[str], subject: str, body: str, cc: list[str] | None = None, bcc: list[str] | None = None, html: bool = False) -> dict[str, Any]:
        msg = EmailMessage()
        msg["To"] = ", ".join(to)
        if cc:
            msg["Cc"] = ", ".join(cc)
        if bcc:
            msg["Bcc"] = ", ".join(bcc)
        msg["Subject"] = subject
        if html:
            msg.add_alternative(body, subtype="html")
        else:
            msg.set_content(body)
        raw = _b64url_encode(msg.as_bytes())
        resp = await self.client.request("POST", f"{GMAIL_BASE}/drafts", json_body={"message": {"raw": raw}})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Gmail create draft failed: {resp.text[:500]}")
        return resp.json()

    async def send_message(self, *, to: list[str], subject: str, body: str, cc: list[str] | None = None, bcc: list[str] | None = None, html: bool = False) -> dict[str, Any]:
        msg = EmailMessage()
        msg["To"] = ", ".join(to)
        if cc:
            msg["Cc"] = ", ".join(cc)
        if bcc:
            msg["Bcc"] = ", ".join(bcc)
        msg["Subject"] = subject
        if html:
            msg.add_alternative(body, subtype="html")
        else:
            msg.set_content(body)
        raw = _b64url_encode(msg.as_bytes())
        resp = await self.client.request("POST", f"{GMAIL_BASE}/messages/send", json_body={"raw": raw})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Gmail send failed: {resp.text[:500]}")
        return resp.json()
