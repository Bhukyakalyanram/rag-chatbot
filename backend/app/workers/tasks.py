import os

from app.core.config import settings
from app.services.ingestion.pipeline import process_document
from app.workers.celery_app import celery_app


def upload_path_for(document_id: str, filename: str) -> str:
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = f"{document_id}_{filename}"
    return os.path.join(settings.UPLOAD_DIR, safe_name)


def save_upload(document_id: str, filename: str, content: bytes) -> str:
    path = upload_path_for(document_id, filename)
    with open(path, "wb") as f:
        f.write(content)
    return path


@celery_app.task(name="ingest_document_task")
def ingest_document_task(document_id: str, file_path: str):
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    process_document(document_id, file_bytes)
