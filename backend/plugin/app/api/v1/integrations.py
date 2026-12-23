from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import current_user
from app.integrations.anthropic.provider import AnthropicProvider
from app.integrations.google.provider import GoogleWorkspaceProvider
from app.integrations.microsoft.provider import Microsoft365Provider
from app.integrations.openai.provider import OpenAIProvider
from app.integrations.registry import registry
from app.integrations.service import IntegrationService

router = APIRouter(prefix="/v1/integrations", tags=["integrations"])

# Register providers once.
if not registry.list():
    registry.register(GoogleWorkspaceProvider())
    registry.register(Microsoft365Provider())
    registry.register(OpenAIProvider())
    registry.register(AnthropicProvider())


def _provider_or_400(provider: str):
    return registry.get(provider)


@router.get("")
async def list_integrations(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    out = []
    for p in registry.list():
        integration = await svc.get_integration(org_id=org.id, provider=p.provider_id)
        out.append(await p.status(session, integration=integration))
    return {"items": out, "total": len(out)}


@router.get("/connected")
async def list_connected_integrations(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    items = []
    for p in registry.list():
        integration = await svc.get_integration(org_id=org.id, provider=p.provider_id)
        status = await p.status(session, integration=integration)
        if status.get("connected"):
            items.append(status)
    return {"items": items, "total": len(items)}


@router.get("/{provider}")
async def get_integration_provider(
    provider: str,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration(org_id=org.id, provider=provider)
    return await p.status(session, integration=integration)


@router.post("/{provider}/connect")
async def connect_integration(
    provider: str,
    body: dict[str, Any] | None = None,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    if p.kind == "oauth":
        return await p.connect(session, org_id=org.id, user=user, payload=body or {})
    # API-key providers: "connect" means configure credentials.
    integration = await svc.get_or_create_integration(org_id=org.id, provider=provider, display_name=p.display_name)
    result = await p.configure(session, integration=integration, payload=body or {}, user=user)
    return result


@router.get("/{provider}/callback")
async def integration_callback(
    provider: str,
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = Query(default=None),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    settings = get_settings()
    frontend = settings.frontend_base_url.rstrip("/")
    if not state:
        return RedirectResponse(url=f"{frontend}/legai/settings/integrations?provider={provider}&status=error&message=Missing+state")
    try:
        result = await p.callback(session, state=state, code=code, error=error, user=None)
        ok = bool(result.get("ok"))
        status = "connected" if ok else "error"
        msg = "Connected" if ok else str(result.get("error") or "Connection failed")
        return RedirectResponse(url=f"{frontend}/legai/settings/integrations?provider={provider}&status={status}&message={msg[:200]}")
    except HTTPException as exc:
        detail = str(exc.detail)
        return RedirectResponse(url=f"{frontend}/legai/settings/integrations?provider={provider}&status=error&message={detail[:200]}")
    except Exception as exc:
        return RedirectResponse(url=f"{frontend}/legai/settings/integrations?provider={provider}&status=error&message={str(exc)[:200]}")


@router.post("/{provider}/test")
async def test_integration(
    provider: str,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider=provider)
    try:
        return await p.test_connection(session, integration=integration, user=user)
    except Exception as exc:
        integration.last_error = svc.safe_error(exc)
        integration.status = "error" if integration.status == "connected" else integration.status
        await svc.audit(organization_id=org.id, integration_id=integration.id, provider=provider, action="test_connection", actor_id=str(user.get("id")), status="error", details={"error": str(exc)[:500]})
        await session.commit()
        raise


@router.put("/{provider}/configure")
async def configure_integration(
    provider: str,
    body: dict[str, Any],
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_or_create_integration(org_id=org.id, provider=provider, display_name=p.display_name)
    return await p.configure(session, integration=integration, payload=body, user=user)


@router.post("/{provider}/sync")
async def sync_integration(
    provider: str,
    body: dict[str, Any] | None = None,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider=provider)
    try:
        return await p.sync(session, integration=integration, payload=body or {}, user=user)
    except Exception as exc:
        integration.last_error = svc.safe_error(exc)
        await svc.audit(organization_id=org.id, integration_id=integration.id, provider=provider, action="sync", actor_id=str(user.get("id")), status="error", details={"error": str(exc)[:500]})
        await session.commit()
        raise


@router.post("/{provider}/disconnect")
async def disconnect_integration(
    provider: str,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider=provider)
    return await p.disconnect(session, integration=integration, user=user)


@router.get("/{provider}/logs")
async def integration_logs(
    provider: str,
    limit: int = 50,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider=provider)
    return {"items": await svc.list_logs(integration, limit=max(1, min(limit, 200)))}


@router.get("/{provider}/status")
async def integration_status(
    provider: str,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    p = _provider_or_400(provider)
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration(org_id=org.id, provider=provider)
    return await p.status(session, integration=integration)


# ---- Provider-specific resource endpoints (real API calls) ----

def _safe_name(name: str) -> str:
    return "".join(c for c in (name or "file") if c.isalnum() or c in ("-", "_", ".", " ")).strip() or "file"


@router.get("/google/gmail/profile")
async def google_gmail_profile(user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.gmail import GmailService

    p = _provider_or_400("google")
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    client = GoogleAPIClient(session, integration)
    return await GmailService(client).profile()


@router.get("/google/gmail/messages")
async def google_gmail_messages(
    q: str | None = None,
    maxResults: int = 20,
    pageToken: str | None = None,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.gmail import GmailService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    client = GoogleAPIClient(session, integration)
    return await GmailService(client).list_messages(query=q, max_results=maxResults, page_token=pageToken)


@router.get("/google/gmail/messages/{message_id}")
async def google_gmail_message(message_id: str, format: str = "full", user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.gmail import GmailService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    client = GoogleAPIClient(session, integration)
    return await GmailService(client).get_message(message_id, format=format)


@router.post("/google/gmail/drafts")
async def google_gmail_create_draft(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.gmail import GmailService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    client = GoogleAPIClient(session, integration)
    result = await GmailService(client).create_draft(
        to=body.get("to") or [],
        subject=str(body.get("subject") or ""),
        body=str(body.get("body") or ""),
        cc=body.get("cc"),
        bcc=body.get("bcc"),
        html=bool(body.get("html")),
    )
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="google", action="gmail_create_draft", actor_id=str(user.get("id")), details={"draftId": result.get("id")})
    await session.commit()
    return result


@router.post("/google/gmail/send")
async def google_gmail_send(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.gmail import GmailService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    client = GoogleAPIClient(session, integration)
    # explicit permission guard by config
    cfg = integration.config or {}
    if not cfg.get("allowSendEmail", False):
        raise HTTPException(status_code=403, detail="Email sending is disabled for this integration. Enable allowSendEmail in Configure.")
    result = await GmailService(client).send_message(
        to=body.get("to") or [],
        subject=str(body.get("subject") or ""),
        body=str(body.get("body") or ""),
        cc=body.get("cc"),
        bcc=body.get("bcc"),
        html=bool(body.get("html")),
    )
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="google", action="gmail_send", actor_id=str(user.get("id")), details={"messageId": result.get("id")})
    await session.commit()
    return result


@router.get("/google/drive/files")
async def google_drive_files(q: str | None = None, pageSize: int = 20, pageToken: str | None = None, folderId: str | None = None, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    return await GoogleDriveService(GoogleAPIClient(session, integration)).list_files(q=q, page_size=pageSize, page_token=pageToken, folder_id=folderId)


@router.get("/google/drive/files/{file_id}")
async def google_drive_file(file_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    return await GoogleDriveService(GoogleAPIClient(session, integration)).get_file(file_id)


@router.get("/google/drive/files/{file_id}/download")
async def google_drive_download(file_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from fastapi.responses import Response
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    drive = GoogleDriveService(GoogleAPIClient(session, integration))
    meta = await drive.get_file(file_id, fields="id,name,mimeType")
    content = await drive.download_file(file_id)
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="google", action="drive_download", actor_id=str(user.get("id")), details={"fileId": file_id, "name": meta.get("name")})
    await session.commit()
    return Response(content=content, media_type=meta.get("mimeType") or "application/octet-stream", headers={"Content-Disposition": f"attachment; filename=\"{_safe_name(meta.get('name') or file_id)}\""})


@router.post("/google/drive/files")
async def google_drive_upload(request: Request, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        raise HTTPException(status_code=400, detail="file is required")
    content = await upload.read()
    name = str(form.get("name") or getattr(upload, "filename", None) or "upload.bin")
    mime_type = str(getattr(upload, "content_type", None) or "application/octet-stream")
    folder_id = form.get("folderId")
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    result = await GoogleDriveService(GoogleAPIClient(session, integration)).upload_file(name=name, content=content, mime_type=mime_type, folder_id=str(folder_id) if folder_id else None)
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="google", action="drive_upload", actor_id=str(user.get("id")), details={"fileId": result.get("id"), "name": result.get("name")})
    await session.commit()
    return result


@router.post("/google/drive/folders")
async def google_drive_create_folder(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    result = await GoogleDriveService(GoogleAPIClient(session, integration)).create_folder(name=str(body.get("name") or "New Folder"), parent_id=body.get("parentId"))
    await session.commit()
    return result


@router.patch("/google/drive/files/{file_id}")
async def google_drive_update(file_id: str, body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    result = await GoogleDriveService(GoogleAPIClient(session, integration)).update_metadata(file_id, name=body.get("name"), description=body.get("description"))
    await session.commit()
    return result


@router.get("/google/drive/files/{file_id}/permissions")
async def google_drive_permissions(file_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.drive import GoogleDriveService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    return await GoogleDriveService(GoogleAPIClient(session, integration)).list_permissions(file_id)


@router.get("/google/calendar/calendars")
async def google_calendars(user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.calendar import GoogleCalendarService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    return await GoogleCalendarService(GoogleAPIClient(session, integration)).list_calendars()


@router.get("/google/calendar/events")
async def google_calendar_events(calendarId: str = "primary", timeMin: str | None = None, timeMax: str | None = None, q: str | None = None, maxResults: int = 25, pageToken: str | None = None, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.calendar import GoogleCalendarService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    return await GoogleCalendarService(GoogleAPIClient(session, integration)).list_events(calendar_id=calendarId, time_min=timeMin, time_max=timeMax, q=q, max_results=maxResults, page_token=pageToken)


@router.post("/google/calendar/events")
async def google_calendar_create_event(body: dict[str, Any], calendarId: str = "primary", user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.calendar import GoogleCalendarService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    result = await GoogleCalendarService(GoogleAPIClient(session, integration)).create_event(calendar_id=calendarId, body=body)
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="google", action="calendar_create_event", actor_id=str(user.get("id")), details={"eventId": result.get("id")})
    await session.commit()
    return result


@router.patch("/google/calendar/events/{event_id}")
async def google_calendar_update_event(event_id: str, body: dict[str, Any], calendarId: str = "primary", user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.calendar import GoogleCalendarService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    result = await GoogleCalendarService(GoogleAPIClient(session, integration)).update_event(event_id, calendar_id=calendarId, body=body)
    await session.commit()
    return result


@router.delete("/google/calendar/events/{event_id}")
async def google_calendar_delete_event(event_id: str, calendarId: str = "primary", user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.google.client import GoogleAPIClient
    from app.integrations.google.calendar import GoogleCalendarService

    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="google")
    result = await GoogleCalendarService(GoogleAPIClient(session, integration)).delete_event(event_id, calendar_id=calendarId)
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="google", action="calendar_delete_event", actor_id=str(user.get("id")), details={"eventId": event_id})
    await session.commit()
    return result


# ---- Microsoft resource endpoints ----

@router.get("/microsoft/outlook/profile")
async def ms_outlook_profile(user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OutlookService(MicrosoftGraphClient(session, integration)).profile()


@router.get("/microsoft/outlook/messages")
async def ms_outlook_messages(top: int = 20, skip: int = 0, search: str | None = None, folder: str | None = None, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OutlookService(MicrosoftGraphClient(session, integration)).list_messages(top=top, skip=skip, search=search, folder=folder)


@router.get("/microsoft/outlook/messages/{message_id}")
async def ms_outlook_message(message_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OutlookService(MicrosoftGraphClient(session, integration)).get_message(message_id)


@router.post("/microsoft/outlook/drafts")
async def ms_outlook_draft(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await OutlookService(MicrosoftGraphClient(session, integration)).create_draft(subject=str(body.get("subject") or ""), body=str(body.get("body") or ""), to=body.get("to") or [], cc=body.get("cc"), bcc=body.get("bcc"), content_type=str(body.get("contentType") or "Text"))
    await session.commit()
    return result


@router.post("/microsoft/outlook/send")
async def ms_outlook_send(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    if not (integration.config or {}).get("allowSendEmail", False):
        raise HTTPException(status_code=403, detail="Email sending is disabled for this integration. Enable allowSendEmail in Configure.")
    result = await OutlookService(MicrosoftGraphClient(session, integration)).send_message(subject=str(body.get("subject") or ""), body=str(body.get("body") or ""), to=body.get("to") or [], cc=body.get("cc"), bcc=body.get("bcc"), content_type=str(body.get("contentType") or "Text"))
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="microsoft", action="outlook_send", actor_id=str(user.get("id")), details={})
    await session.commit()
    return result


@router.get("/microsoft/outlook/messages/{message_id}/attachments")
async def ms_outlook_attachments(message_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OutlookService(MicrosoftGraphClient(session, integration)).list_attachments(message_id)


@router.get("/microsoft/outlook/folders")
async def ms_outlook_folders(user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.outlook import OutlookService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OutlookService(MicrosoftGraphClient(session, integration)).list_folders()


@router.get("/microsoft/onedrive/items")
async def ms_onedrive_items(path: str | None = None, search: str | None = None, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OneDriveService(MicrosoftGraphClient(session, integration)).list_items(path=path, search=search)


@router.get("/microsoft/onedrive/items/{item_id}")
async def ms_onedrive_item(item_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await OneDriveService(MicrosoftGraphClient(session, integration)).get_item(item_id)


@router.get("/microsoft/onedrive/items/{item_id}/download")
async def ms_onedrive_download(item_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from fastapi.responses import Response
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    od = OneDriveService(MicrosoftGraphClient(session, integration))
    meta = await od.get_item(item_id)
    content = await od.download_item(item_id)
    await session.commit()
    return Response(content=content, media_type=meta.get("file", {}).get("mimeType") or "application/octet-stream", headers={"Content-Disposition": f"attachment; filename=\"{_safe_name(meta.get('name') or item_id)}\""})


@router.post("/microsoft/onedrive/items")
async def ms_onedrive_upload(request: Request, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        raise HTTPException(status_code=400, detail="file is required")
    content = await upload.read()
    name = str(form.get("name") or getattr(upload, "filename", None) or "upload.bin")
    parent_id = form.get("parentId")
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await OneDriveService(MicrosoftGraphClient(session, integration)).upload_item(name=name, content=content, parent_id=str(parent_id) if parent_id else None)
    await session.commit()
    return result


@router.post("/microsoft/onedrive/folders")
async def ms_onedrive_create_folder(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await OneDriveService(MicrosoftGraphClient(session, integration)).create_folder(name=str(body.get("name") or "New Folder"), parent_id=body.get("parentId"))
    await session.commit()
    return result


@router.patch("/microsoft/onedrive/items/{item_id}")
async def ms_onedrive_update(item_id: str, body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await OneDriveService(MicrosoftGraphClient(session, integration)).update_item(item_id, name=body.get("name"))
    await session.commit()
    return result


@router.post("/microsoft/onedrive/items/{item_id}/share")
async def ms_onedrive_share(item_id: str, body: dict[str, Any] | None = None, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.onedrive import OneDriveService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await OneDriveService(MicrosoftGraphClient(session, integration)).create_share_link(item_id, type=str((body or {}).get("type") or "view"), scope=str((body or {}).get("scope") or "organization"))
    await session.commit()
    return result


@router.get("/microsoft/calendar/calendars")
async def ms_calendars(user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.calendar import MicrosoftCalendarService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await MicrosoftCalendarService(MicrosoftGraphClient(session, integration)).list_calendars()


@router.get("/microsoft/calendar/events")
async def ms_calendar_events(top: int = 25, skip: int = 0, start: str | None = None, end: str | None = None, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.calendar import MicrosoftCalendarService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    return await MicrosoftCalendarService(MicrosoftGraphClient(session, integration)).list_events(top=top, skip=skip, start=start, end=end)


@router.post("/microsoft/calendar/events")
async def ms_calendar_create(body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.calendar import MicrosoftCalendarService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await MicrosoftCalendarService(MicrosoftGraphClient(session, integration)).create_event(body)
    await session.commit()
    return result


@router.patch("/microsoft/calendar/events/{event_id}")
async def ms_calendar_update(event_id: str, body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.calendar import MicrosoftCalendarService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await MicrosoftCalendarService(MicrosoftGraphClient(session, integration)).update_event(event_id, body)
    await session.commit()
    return result


@router.delete("/microsoft/calendar/events/{event_id}")
async def ms_calendar_delete(event_id: str, user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    from app.integrations.microsoft.client import MicrosoftGraphClient
    from app.integrations.microsoft.calendar import MicrosoftCalendarService
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="microsoft")
    result = await MicrosoftCalendarService(MicrosoftGraphClient(session, integration)).delete_event(event_id)
    await session.commit()
    return result


# ---- AI provider action endpoints ----

@router.post("/openai/actions/{action}")
async def openai_action(action: str, body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="openai")
    provider = _provider_or_400("openai")
    result = await provider.run_action(session, integration=integration, action=action, payload=body)
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="openai", action=f"action:{action}", actor_id=str(user.get("id")), details={"model": body.get("model")})
    await session.commit()
    return result


@router.post("/anthropic/actions/{action}")
async def anthropic_action(action: str, body: dict[str, Any], user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    svc = IntegrationService(session)
    org = await svc.resolve_org(user)
    await svc.require_org_admin(org, user)
    integration = await svc.get_integration_or_404(org_id=org.id, provider="anthropic")
    provider = _provider_or_400("anthropic")
    result = await provider.run_action(session, integration=integration, action=action, payload=body)
    await svc.audit(organization_id=org.id, integration_id=integration.id, provider="anthropic", action=f"action:{action}", actor_id=str(user.get("id")), details={"model": body.get("model")})
    await session.commit()
    return result
