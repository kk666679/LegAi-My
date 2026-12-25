from __future__ import annotations

from typing import Any

from fastapi import HTTPException

GRAPH = "https://graph.microsoft.com/v1.0"


class OneDriveService:
    def __init__(self, client):
        self.client = client

    async def list_items(self, *, path: str | None = None, search: str | None = None) -> dict[str, Any]:
        if search:
            resp = await self.client.request("GET", f"{GRAPH}/me/drive/root/search(q='{search}')")
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail=f"OneDrive search failed: {resp.text[:500]}")
            return resp.json()
        if path:
            clean = path.strip("/")
            url = f"{GRAPH}/me/drive/root:/{clean}:/children"
        else:
            url = f"{GRAPH}/me/drive/root/children"
        return await self.client.get_json(url)

    async def get_item(self, item_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me/drive/items/{item_id}")

    async def download_item(self, item_id: str) -> bytes:
        resp = await self.client.request("GET", f"{GRAPH}/me/drive/items/{item_id}/content")
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"OneDrive download failed: {resp.text[:500]}")
        return resp.content

    async def upload_item(self, *, name: str, content: bytes, parent_id: str | None = None) -> dict[str, Any]:
        if parent_id:
            url = f"{GRAPH}/me/drive/items/{parent_id}:/{name}:/content"
        else:
            url = f"{GRAPH}/me/drive/root:/{name}:/content"
        resp = await self.client.request("PUT", url, data=content, headers={"Content-Type": "application/octet-stream"})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"OneDrive upload failed: {resp.text[:500]}")
        return resp.json()

    async def create_folder(self, *, name: str, parent_id: str | None = None) -> dict[str, Any]:
        url = f"{GRAPH}/me/drive/items/{parent_id}/children" if parent_id else f"{GRAPH}/me/drive/root/children"
        payload = {"name": name, "folder": {}, "@microsoft.graph.conflictBehavior": "rename"}
        resp = await self.client.request("POST", url, json_body=payload)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"OneDrive create folder failed: {resp.text[:500]}")
        return resp.json()

    async def update_item(self, item_id: str, *, name: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        resp = await self.client.request("PATCH", f"{GRAPH}/me/drive/items/{item_id}", json_body=body)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"OneDrive update failed: {resp.text[:500]}")
        return resp.json()

    async def create_share_link(self, item_id: str, *, type: str = "view", scope: str = "organization") -> dict[str, Any]:
        resp = await self.client.request("POST", f"{GRAPH}/me/drive/items/{item_id}/createLink", json_body={"type": type, "scope": scope})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"OneDrive share failed: {resp.text[:500]}")
        return resp.json()
