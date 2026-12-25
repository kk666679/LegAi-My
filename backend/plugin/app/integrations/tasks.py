from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from app.core.db import get_sessionmaker
from app.core.logging import get_logger
from app.integrations.anthropic.provider import AnthropicProvider
from app.integrations.google.provider import GoogleWorkspaceProvider
from app.integrations.microsoft.provider import Microsoft365Provider
from app.integrations.openai.provider import OpenAIProvider
from app.integrations.service import IntegrationService
from app.models.integration import IntegrationSyncJob, OrganizationIntegration
from app.workers.celery_app import celery

log = get_logger(__name__)

PROVIDERS = {
    "google": GoogleWorkspaceProvider(),
    "microsoft": Microsoft365Provider(),
    "openai": OpenAIProvider(),
    "anthropic": AnthropicProvider(),
}


async def _run_sync_job(job_id: str) -> dict[str, Any]:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        job = (await session.execute(select(IntegrationSyncJob).where(IntegrationSyncJob.id == job_id))).scalar_one_or_none()
        if job is None:
            return {"ok": False, "error": "job not found"}
        integration = await session.get(OrganizationIntegration, job.integration_id)
        if integration is None:
            return {"ok": False, "error": "integration not found"}
        provider = PROVIDERS.get(integration.provider)
        if provider is None:
            return {"ok": False, "error": "provider not registered"}
        svc = IntegrationService(session)
        try:
            await svc.mark_job_running(job)
            # Use system actor for scheduled/background jobs.
            result = await provider.sync(session, integration=integration, payload=job.payload or {}, user={"id": job.created_by or "system", "role": "org_admin"})
            # provider.sync commits in current implementation; ensure status is coherent
            job = (await session.execute(select(IntegrationSyncJob).where(IntegrationSyncJob.id == job_id))).scalar_one_or_none()
            return {"ok": True, "jobId": job_id, "result": result}
        except Exception as exc:
            log.exception("integration_sync_job_failed", job_id=job_id, provider=integration.provider, error=str(exc))
            await session.rollback()
            # reload and mark failed
            async with sessionmaker() as session2:
                job2 = (await session2.execute(select(IntegrationSyncJob).where(IntegrationSyncJob.id == job_id))).scalar_one_or_none()
                integration2 = await session2.get(OrganizationIntegration, job.integration_id) if job else None
                svc2 = IntegrationService(session2)
                if job2:
                    job2.status = "failed"
                    job2.finished_at = datetime.now(UTC)
                    job2.error = str(exc)[:4000]
                if integration2:
                    integration2.last_error = str(exc)[:1000]
                await session2.commit()
            raise


@celery.task(bind=True, max_retries=3, name="app.integrations.tasks.run_integration_sync_job")
def run_integration_sync_job(self, job_id: str) -> dict[str, Any]:
    try:
        return asyncio.run(_run_sync_job(job_id))
    except Exception as exc:
        raise self.retry(exc=exc, countdown=min(300, 30 * (self.request.retries + 1))) from exc
