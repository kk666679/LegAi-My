from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException

DRIVE_BASE = "https://www.googleapis.com/drive/v3"
DRIVE_UPLOAD_BASE = "https://www.googleapis.com/upload/drive/v3"


class GoogleDriveService:
    def __init__(self, client):
        self.client = client

    async def list_files(self, *, q: str | None = None, page_size: int = 20, page_token: str | None = None, folder_id: str | None = None, fields: str = "nextPageToken,files(id,name,mimeType,size,modifiedTime,webViewLink,parents,owners)") -> dict[str, Any]:
        query_parts = ["trashed = false"]
        if folder_id:
            query_parts.append(f"'{folder_id}' in parents")
        if q:
            safe = q.replace("'", "\\'")
            query_parts.append(f"fullText contains '{safe}'")
        params: dict[str, Any] = {"pageSize": max(1, min(page_size, 100)), "fields": fields, "q": " and ".join(query_parts)}
        if page_token:
            params["pageToken"] = page_token
        return await self.client.get_json(f"{DRIVE_BASE}/files", params=params)

    async def get_file(self, file_id: str, *, fields: str = "id,name,mimeType,size,modifiedTime,webViewLink,parents,owners,permissions") -> dict[str, Any]:
        return await self.client.get_json(f"{DRIVE_BASE}/files/{file_id}", params={"fields": fields})

    async def download_file(self, file_id: str) -> bytes:
        resp = await self.client.request("GET", f"{DRIVE_BASE}/files/{file_id}", params={"alt": "media"})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Drive download failed: {resp.text[:500]}")
        return resp.content

    async def upload_file(self, *, name: str, content: bytes, mime_type: str = "application/octet-stream", folder_id: str | None = None) -> dict[str, Any]:
        metadata: dict[str, Any] = {"name": name}
        if folder_id:
            metadata["parents"] = [folder_id]
        boundary = "legai-drive-boundary"
        body = (
            f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"
            f"{json.dumps(metadata)}\r\n"
            f"--{boundary}\r\nContent-Type: {mime_type}\r\n\r\n"
        ).encode("utf-8") + content + f"\r\n--{boundary}--".encode("utf-8")
        resp = await self.client.request(
            "POST",
            f"{DRIVE_UPLOAD_BASE}/files",
            params={"uploadType": "multipart", "fields": "id,name,mimeType,size,webViewLink,parents"},
            data=body,
            headers={"Content-Type": f"multipart/related; boundary={boundary}"},
        )
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Drive upload failed: {resp.text[:500]}")
        return resp.json()

    async def create_folder(self, *, name: str, parent_id: str | None = None) -> dict[str, Any]:
        metadata: dict[str, Any] = {"name": name, "mimeType": "application/vnd.google-apps.folder"}
        if parent_id:
            metadata["parents"] = [parent_id]
        resp = await self.client.request("POST", f"{DRIVE_BASE}/files", json_body=metadata, params={"fields": "id,name,mimeType,webViewLink,parents"})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Drive create folder failed: {resp.text[:500]}")
        return resp.json()

    async def update_metadata(self, file_id: str, *, name: str | None = None, description: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if description is not None:
            body["description"] = description
        resp = await self.client.request("PATCH", f"{DRIVE_BASE}/files/{file_id}", json_body=body, params={"fields": "id,name,description,mimeType,modifiedTime"})
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Drive update failed: {resp.text[:500]}")
        return resp.json()

    async def list_permissions(self, file_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"{DRIVE_BASE}/files/{file_id}/permissions", params={"fields": "permissions(id,type,role,emailAddress,displayName)"})
