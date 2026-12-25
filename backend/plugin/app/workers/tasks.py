from __future__ import annotations

import asyncio
import uuid
from typing import Any

from celery import states
from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import select

from app.core.db import SessionLocal
from app.core.logging import get_logger
from app.models.agent import AgentRun
from app.services.agents import AgentService
from app.workers.celery_app import celery

log = get_logger(__name__)


def _validate_run_id(run_id: str) -> uuid.UUID:
    try:
        return uuid.UUID(str(run_id))
    except Exception as exc:
        raise ValueError(f"Invalid run_id: {run_id!r}") from exc


async def _execute(run_id: uuid.UUID) -> dict[str, Any]:
    async with SessionLocal() as session:
        run = await AgentService.execute_run(session, run_id)
        return {"run_id": str(run.id), "status": run.status, "severity": run.severity}


async def _mark_failed(run_id: uuid.UUID, error: str) -> None:
    async with SessionLocal() as session:
        res = await session.execute(select(AgentRun).where(AgentRun.id == run_id))
        run = res.scalar_one_or_none()
        if run is None:
            return
        if run.status not in {"done", "failed", "cancelled"}:
            run.status = "failed"
            run.error = (error or "task failed")[:4000]
            await session.commit()


@celery.task(
    bind=True,
    max_retries=2,
    name="app.workers.tasks.execute_agent_run",
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    queue="agents",
)
def execute_agent_run(self, run_id: str) -> dict[str, Any]:
    run_uuid = _validate_run_id(run_id)
    log.info("worker_execute_agent_run_start", run_id=str(run_uuid), task_id=self.request.id)
    try:
        result = asyncio.run(_execute(run_uuid))
        log.info("worker_execute_agent_run_done", run_id=str(run_uuid), status=result.get("status"))
        return result
    except SoftTimeLimitExceeded:
        log.error("worker_execute_agent_run_soft_timeout", run_id=str(run_uuid))
        asyncio.run(_mark_failed(run_uuid, "soft time limit exceeded"))
        raise
    except Exception as exc:
        log.exception("worker_execute_agent_run_error", run_id=str(run_uuid), error=str(exc))
        if self.request.retries >= self.max_retries:
            asyncio.run(_mark_failed(run_uuid, str(exc)))
            raise
        raise self.retry(exc=exc, countdown=min(30, 10 * (self.request.retries + 1))) from exc


def get_task_status(task_id: str) -> dict[str, Any]:
    """Read Celery task status without executing the task."""
    result = celery.AsyncResult(task_id)
    payload: dict[str, Any] = {
        "task_id": task_id,
        "state": result.state,
        "ready": result.ready(),
        "successful": result.successful() if result.ready() else False,
    }
    if result.state == states.FAILURE:
        payload["error"] = str(result.result)
    elif result.ready():
        payload["result"] = result.result
    info = result.info
    if isinstance(info, dict):
        payload["info"] = info
    return payload
