from __future__ import annotations

from typing import Any

from fastapi import HTTPException

GRAPH = "https://graph.microsoft.com/v1.0"


class OutlookService:
    def __init__(self, client):
        self.client = client

    async def profile(self) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me")

    async def list_messages(self, *, top: int = 20, skip: int = 0, search: str | None = None, folder: str | None = None) -> dict[str, Any]:
        path = f"{GRAPH}/me/mailFolders/{folder}/messages" if folder else f"{GRAPH}/me/messages"
        params: dict[str, Any] = {"$top": max(1, min(top, 100)), "$skip": max(0, skip), "$orderby": "receivedDateTime desc"}
        headers = {}
        if search:
            params["$search"] = f'"{search}"'
            headers["ConsistencyLevel"] = "eventual"
        resp = await self.client.request("GET", path, params=params, headers=headers)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Outlook list failed: {resp.text[:500]}")
        return resp.json()

    async def get_message(self, message_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me/messages/{message_id}")

    async def create_draft(self, *, subject: str, body: str, to: list[str], cc: list[str] | None = None, bcc: list[str] | None = None, content_type: str = "Text") -> dict[str, Any]:
        payload = {
            "subject": subject,
            "body": {"contentType": content_type, "content": body},
            "toRecipients": [{"emailAddress": {"address": addr}} for addr in to],
            "ccRecipients": [{"emailAddress": {"address": addr}} for addr in (cc or [])],
            "bccRecipients": [{"emailAddress": {"address": addr}} for addr in (bcc or [])],
        }
        resp = await self.client.request("POST", f"{GRAPH}/me/messages", json_body=payload)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Outlook draft failed: {resp.text[:500]}")
        return resp.json()

    async def send_message(self, *, subject: str, body: str, to: list[str], cc: list[str] | None = None, bcc: list[str] | None = None, content_type: str = "Text", save_to_sent_items: bool = True) -> dict[str, Any]:
        payload = {
            "message": {
                "subject": subject,
                "body": {"contentType": content_type, "content": body},
                "toRecipients": [{"emailAddress": {"address": addr}} for addr in to],
                "ccRecipients": [{"emailAddress": {"address": addr}} for addr in (cc or [])],
                "bccRecipients": [{"emailAddress": {"address": addr}} for addr in (bcc or [])],
            },
            "saveToSentItems": save_to_sent_items,
        }
        resp = await self.client.request("POST", f"{GRAPH}/me/sendMail", json_body=payload)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Outlook send failed: {resp.text[:500]}")
        return {"sent": True}

    async def list_attachments(self, message_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me/messages/{message_id}/attachments")

    async def list_folders(self) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me/mailFolders")
