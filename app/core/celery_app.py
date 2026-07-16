"""Celery app instance — workers import this."""
from __future__ import annotations

from celery import Celery

from app.core.config import get_settings

_settings = get_settings()

celery_app = Celery(
    "mandarin_cargo_ai",
    broker=_settings.CELERY_BROKER_URL,
    backend=_settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.embedding_tasks",
        "app.tasks.cleanup_tasks",
        "app.tasks.sync_tasks",
    ],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_time_limit=300,
    task_soft_time_limit=270,
    timezone="UTC",
    enable_utc=True,
    result_expires=3600,
)


celery_app.conf.beat_schedule = {
    "cleanup-expired-pending-hourly": {
        "task": "app.tasks.cleanup_tasks.cleanup_expired_pending",
        "schedule": 3600.0,
    },
    "backfill-missing-embeddings-15min": {
        "task": "app.tasks.embedding_tasks.backfill_missing_embeddings",
        "schedule": 900.0,
        "kwargs": {"limit": 100},
    },
    "bot-heartbeat-1min": {
        "task": "app.tasks.sync_tasks.heartbeat",
        "schedule": 60.0,
    },
}
