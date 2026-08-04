"""Celery app for background ingestion jobs (FR-5: async processing)."""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "kb_chatbot",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    broker_connection_timeout=1.0,
    broker_connection_retry=False,
    broker_connection_retry_on_startup=False,
)

# Ensure tasks module is registered
import app.workers.tasks  # noqa: E402,F401
