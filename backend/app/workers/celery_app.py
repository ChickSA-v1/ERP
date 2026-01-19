"""Celery application configuration."""

from celery import Celery

from app.config import settings

# Create Celery app
celery_app = Celery(
    "dataweave",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks.extraction_task"],
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Riyadh",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10 minutes max
    task_soft_time_limit=540,  # 9 minutes soft limit
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)

# Task routing
celery_app.conf.task_routes = {
    "app.workers.tasks.extraction_task.*": {"queue": "extraction"},
    "app.workers.tasks.email_task.*": {"queue": "email"},
}

# Scheduled tasks (beat)
celery_app.conf.beat_schedule = {
    # Email polling (if enabled)
    "poll-email-inbox": {
        "task": "app.workers.tasks.email_task.poll_inbox",
        "schedule": settings.email_poll_interval_seconds,
        "options": {"queue": "email"},
    },
}
