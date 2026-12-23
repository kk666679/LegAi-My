from __future__ import annotations

from typing import Any

from fastapi import HTTPException

GRAPH = "https://graph.microsoft.com/v1.0"


class MicrosoftCalendarService:
    def __init__(self, client):
        self.client = client

    async def list_calendars(self) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me/calendars")

    async def list_events(self, *, top: int = 25, skip: int = 0, start: str | None = None, end: str | None = None) -> dict[str, Any]:
        if start and end:
            params = {"startDateTime": start, "endDateTime": end, "$top": max(1, min(top, 100)), "$skip": max(0, skip)}
            return await self.client.get_json(f"{GRAPH}/me/calendarView", params=params)
        params = {"$top": max(1, min(top, 100)), "$skip": max(0, skip), "$orderby": "start/dateTime"}
        return await self.client.get_json(f"{GRAPH}/me/events", params=params)

    async def get_event(self, event_id: str) -> dict[str, Any]:
        return await self.client.get_json(f"{GRAPH}/me/events/{event_id}")

    async def create_event(self, body: dict[str, Any]) -> dict[str, Any]:
        resp = await self.client.request("POST", f"{GRAPH}/me/events", json_body=body)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Microsoft Calendar create failed: {resp.text[:500]}")
        return resp.json()

    async def update_event(self, event_id: str, body: dict[str, Any]) -> dict[str, Any]:
        resp = await self.client.request("PATCH", f"{GRAPH}/me/events/{event_id}", json_body=body)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Microsoft Calendar update failed: {resp.text[:500]}")
        return resp.json()

    async def delete_event(self, event_id: str) -> dict[str, Any]:
        resp = await self.client.request("DELETE", f"{GRAPH}/me/events/{event_id}")
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Microsoft Calendar delete failed: {resp.text[:500]}")
        return {"deleted": True, "eventId": event_id}
