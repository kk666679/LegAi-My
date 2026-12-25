from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.integrations.crypto import CredentialEncryptionService
from app.models.integration import (
    ExternalAccountMapping,
    IntegrationAuditLog,
    IntegrationCredential,
    IntegrationPermission,
    IntegrationSyncJob,
    IntegrationSyncLog,
    OrganizationIntegration,
)
from app.models.rbac import Organization, OrganizationMember, UserRole


def utcnow() -> datetime:
    return datetime.now(UTC)


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            lk = str(k).lower()
            if any(s in lk for s in ("token", "secret", "password", "api_key", "apikey", "authorization", "client_secret")):
                out[k] = "[REDACTED]"
            else:
                out[k] = _redact(v)
        return out
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


class IntegrationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.crypto = CredentialEncryptionService()
        self.settings = get_settings()

    async def resolve_org(self, user: dict[str, Any]) -> Organization:
        # Dev fallback: use/create a default org so local integrations can be exercised.
        user_id = str(user.get("id") or "")
        uid: uuid.UUID | None = None
        try:
            uid = uuid.UUID(user_id)
        except Exception:
            uid = None

        if uid is not None:
            membership = (
                await self.session.execute(
                    select(OrganizationMember)
                    .where(OrganizationMember.user_id == uid)
                    .order_by(OrganizationMember.joined_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if membership is not None:
                org = await self.session.get(Organization, membership.organization_id)
                if org is not None:
                    return org

        if self.settings.app_env == "development" and self.settings.allow_dev_login:
            existing = (await self.session.execute(select(Organization).order_by(Organization.created_at.asc()).limit(1))).scalar_one_or_none()
            if existing is not None:
                return existing
            org = Organization(name="Development Organization", jurisdiction="MY", settings={"slug": "dev"})
            self.session.add(org)
            await self.session.flush()
            return org

        raise HTTPException(status_code=403, detail="Organization membership required")

    async def require_org_admin(self, org: Organization, user: dict[str, Any]) -> None:
        role = str(user.get("role") or "")
        if role in {UserRole.ORG_ADMIN.value, UserRole.SUPER_ADMIN.value, "dev", "admin"}:
            return
        user_id = str(user.get("id") or "")
        try:
            uid = uuid.UUID(user_id)
        except Exception as err:
            raise HTTPException(status_code=401, detail="Invalid user") from err
        membership = (
            await self.session.execute(
                select(OrganizationMember).where(
                    OrganizationMember.organization_id == org.id,
                    OrganizationMember.user_id == uid,
                )
            )
        ).scalar_one_or_none()
        if membership is None or membership.role not in (UserRole.ORG_ADMIN, UserRole.SUPER_ADMIN):
            raise HTTPException(status_code=403, detail="Organization admin access required")

    async def get_or_create_integration(self, *, org_id: uuid.UUID, provider: str, display_name: str | None = None) -> OrganizationIntegration:
        row = (
            await self.session.execute(
                select(OrganizationIntegration).where(
                    OrganizationIntegration.organization_id == org_id,
                    OrganizationIntegration.provider == provider,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            row = OrganizationIntegration(
                organization_id=org_id,
                provider=provider,
                status="disconnected",
                display_name=display_name,
                config={},
                granted_scopes=[],
                enabled=True,
            )
            self.session.add(row)
            await self.session.flush()
        return row

    async def get_integration(self, *, org_id: uuid.UUID, provider: str) -> OrganizationIntegration | None:
        return (
            await self.session.execute(
                select(OrganizationIntegration).where(
                    OrganizationIntegration.organization_id == org_id,
                    OrganizationIntegration.provider == provider,
                )
            )
        ).scalar_one_or_none()

    async def get_integration_or_404(self, *, org_id: uuid.UUID, provider: str) -> OrganizationIntegration:
        row = await self.get_integration(org_id=org_id, provider=provider)
        if row is None:
            raise HTTPException(status_code=404, detail="Integration not configured")
        return row

    async def upsert_credential(self, *, integration: OrganizationIntegration, credential_type: str, payload: dict[str, Any], token_expires_at: datetime | None = None) -> IntegrationCredential:
        # keep latest active credential per type; revoke previous
        existing = (
            await self.session.execute(
                select(IntegrationCredential)
                .where(
                    IntegrationCredential.integration_id == integration.id,
                    IntegrationCredential.credential_type == credential_type,
                    IntegrationCredential.revoked_at.is_(None),
                )
                .order_by(IntegrationCredential.created_at.desc())
            )
        ).scalars().all()
        for cred in existing:
            cred.revoked_at = utcnow()
        encrypted = self.crypto.encrypt(payload)
        cred = IntegrationCredential(
            integration_id=integration.id,
            credential_type=credential_type,
            encrypted_payload=encrypted,
            key_id=self.crypto.key_id,
            token_expires_at=token_expires_at,
        )
        self.session.add(cred)
        await self.session.flush()
        return cred

    async def get_active_credential(self, integration: OrganizationIntegration, credential_type: str) -> IntegrationCredential | None:
        return (
            await self.session.execute(
                select(IntegrationCredential)
                .where(
                    IntegrationCredential.integration_id == integration.id,
                    IntegrationCredential.credential_type == credential_type,
                    IntegrationCredential.revoked_at.is_(None),
                )
                .order_by(IntegrationCredential.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    async def decrypt_credential(self, cred: IntegrationCredential) -> dict[str, Any]:
        return self.crypto.decrypt(cred.encrypted_payload)

    async def set_permissions(self, integration: OrganizationIntegration, scopes: list[str]) -> None:
        existing = (
            await self.session.execute(select(IntegrationPermission).where(IntegrationPermission.integration_id == integration.id))
        ).scalars().all()
        by_scope = {p.scope: p for p in existing}
        wanted = {s for s in scopes if s}
        for scope in wanted:
            if scope in by_scope:
                by_scope[scope].granted = True
            else:
                self.session.add(IntegrationPermission(integration_id=integration.id, scope=scope, granted=True))
        for scope, row in by_scope.items():
            if scope not in wanted:
                row.granted = False
        integration.granted_scopes = sorted(wanted)
        await self.session.flush()

    async def upsert_account(self, *, integration: OrganizationIntegration, external_account_id: str, external_email: str | None, external_name: str | None, profile: dict[str, Any], is_primary: bool = True) -> ExternalAccountMapping:
        row = (
            await self.session.execute(
                select(ExternalAccountMapping).where(
                    ExternalAccountMapping.integration_id == integration.id,
                    ExternalAccountMapping.external_account_id == external_account_id,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            row = ExternalAccountMapping(
                integration_id=integration.id,
                external_account_id=external_account_id,
                external_email=external_email,
                external_name=external_name,
                profile=profile,
                is_primary=is_primary,
            )
            self.session.add(row)
        else:
            row.external_email = external_email
            row.external_name = external_name
            row.profile = profile
            row.is_primary = is_primary
        if is_primary:
            others = (
                await self.session.execute(
                    select(ExternalAccountMapping).where(
                        ExternalAccountMapping.integration_id == integration.id,
                        ExternalAccountMapping.external_account_id != external_account_id,
                    )
                )
            ).scalars().all()
            for other in others:
                other.is_primary = False
        await self.session.flush()
        return row

    async def primary_account(self, integration: OrganizationIntegration) -> ExternalAccountMapping | None:
        return (
            await self.session.execute(
                select(ExternalAccountMapping)
                .where(ExternalAccountMapping.integration_id == integration.id)
                .order_by(ExternalAccountMapping.is_primary.desc(), ExternalAccountMapping.created_at.asc())
                .limit(1)
            )
        ).scalar_one_or_none()

    async def audit(self, *, organization_id: uuid.UUID | None, integration_id: uuid.UUID | None, provider: str, action: str, actor_id: str | None, status: str = "ok", details: dict[str, Any] | None = None) -> None:
        self.session.add(
            IntegrationAuditLog(
                organization_id=organization_id,
                integration_id=integration_id,
                provider=provider,
                action=action,
                actor_id=actor_id,
                status=status,
                details=_redact(details or {}),
            )
        )
        await self.session.flush()

    async def create_sync_job(self, *, integration: OrganizationIntegration, actor_id: str | None, job_type: str, payload: dict[str, Any], idempotency_key: str | None = None) -> IntegrationSyncJob:
        job = IntegrationSyncJob(
            integration_id=integration.id,
            job_type=job_type,
            status="queued",
            payload=_redact(payload),
            attempts=0,
            idempotency_key=idempotency_key,
            created_by=actor_id,
        )
        self.session.add(job)
        await self.session.flush()
        self.session.add(IntegrationSyncLog(job_id=job.id, level="info", message="Sync job queued", data=_redact(payload)))
        await self.session.flush()
        return job

    async def mark_job_running(self, job: IntegrationSyncJob) -> None:
        job.status = "running"
        job.started_at = utcnow()
        job.attempts = int(job.attempts or 0) + 1
        await self.session.flush()

    async def mark_job_done(self, job: IntegrationSyncJob, *, ok: bool, result: dict[str, Any] | None = None, error: str | None = None) -> None:
        job.status = "succeeded" if ok else "failed"
        job.finished_at = utcnow()
        job.result = _redact(result or {})
        job.error = error[:4000] if error else None
        self.session.add(IntegrationSyncLog(job_id=job.id, level="info" if ok else "error", message="Sync job finished" if ok else "Sync job failed", data={"ok": ok, "error": error}))
        await self.session.flush()

    async def list_logs(self, integration: OrganizationIntegration, limit: int = 50) -> list[dict[str, Any]]:
        rows = (
            await self.session.execute(
                select(IntegrationAuditLog)
                .where(IntegrationAuditLog.integration_id == integration.id)
                .order_by(IntegrationAuditLog.created_at.desc())
                .limit(limit)
            )
        ).scalars().all()
        return [
            {
                "id": str(r.id),
                "provider": r.provider,
                "action": r.action,
                "status": r.status,
                "actorId": r.actor_id,
                "details": r.details,
                "createdAt": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]

    def safe_error(self, err: Exception) -> str:
        msg = str(err) or err.__class__.__name__
        # redact obvious secrets
        for token in ("Bearer ", "sk-", "AIza", "ya29."):
            if token in msg:
                msg = msg.replace(token, "[REDACTED]")
        return msg[:1000]
