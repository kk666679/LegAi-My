from __future__ import annotations

from typing import Any

from fastapi import HTTPException

CAL_BASE = "https://www.googleapis.com/calendar/v3"


class GoogleCalendarService:
    def __init__(self, client):
        self.client = client

    async def list_calendars(self) -> dict[str, Any]:
        return await self.client.get_json(f"{CAL_BASE}/users/me/calendarList")

    async def list_events(self, *, calendar_id: str = "primary", time_min: str | None = None, time_max: str | None = None, q: str | None = None, max_results: int = 25, page_token: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {"maxResults": max(1, min(max_results, 250)), "singleEvents": "true", "orderBy": "startTime"}
        if time_min:
            params["timeMin"] = time_min
        if time_max:
            params["timeMax"] = time_max
        if q:
            params["q"] = q
        if page_token:
            params["pageToken"] = page_token
        return await self.client.get_json(f"{CAL_BASE}/calendars/{calendar_id}/events", params=params)

    async def get_event(self, event_id: str, *, calendar_id: str = "primary") -> dict[str, Any]:
        return await self.client.get_json(f"{CAL_BASE}/calendars/{calendar_id}/events/{event_id}")

    async def create_event(self, *, calendar_id: str = "primary", body: dict[str, Any]) -> dict[str, Any]:
        resp = await self.client.request("POST", f"{CAL_BASE}/calendars/{calendar_id}/events", json_body=body)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Calendar create failed: {resp.text[:500]}")
        return resp.json()

    async def update_event(self, event_id: str, *, calendar_id: str = "primary", body: dict[str, Any]) -> dict[str, Any]:
        resp = await self.client.request("PATCH", f"{CAL_BASE}/calendars/{calendar_id}/events/{event_id}", json_body=body)
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Calendar update failed: {resp.text[:500]}")
        return resp.json()

    async def delete_event(self, event_id: str, *, calendar_id: str = "primary") -> dict[str, Any]:
        resp = await self.client.request("DELETE", f"{CAL_BASE}/calendars/{calendar_id}/events/{event_id}")
        if resp.status_code >= 400:
            raise HTTPException(status_code=resp.status_code, detail=f"Google Calendar delete failed: {resp.text[:500]}")
        return {"deleted": True, "eventId": event_id}
