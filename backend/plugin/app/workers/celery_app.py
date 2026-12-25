from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery = Celery(
    "legal_agents",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks", "app.integrations.tasks"],
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    event_serializer="json",
    accept_content=["json"],
    result_accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",
    task_create_missing_queues=True,
    task_time_limit=3600,
    task_soft_time_limit=3300,
    result_expires=86400,
    broker_connection_retry_on_startup=True,
    task_track_started=True,
    task_send_sent_event=True,
    worker_send_task_events=True,
)

celery.conf.task_routes = {
    "app.workers.tasks.execute_agent_run": {"queue": "agents"},
}
