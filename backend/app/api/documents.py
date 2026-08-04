import logging
import os
import threading
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user, require_role
from app.core.audit import record_audit
from app.models import User, Document, Collection, Chunk
from app.models.document import SourceType, DocumentStatus
from app.schemas.document import DocumentOut, ChunkOut, CollectionCreate, CollectionOut
from app.workers.tasks import save_upload, ingest_document_task
from app.services.retrieval.vector_store import delete_document_vectors

logger = logging.getLogger(__name__)

router = APIRouter(tags=["documents"])


# ---------- Collections ----------

@router.post("/collections", response_model=CollectionOut, status_code=status.HTTP_201_CREATED)
def create_collection(
    payload: CollectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    collection = Collection(**payload.model_dump())
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return collection


@router.get("/collections", response_model=list[CollectionOut])
def list_collections(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Collection).order_by(Collection.name).all()


# ---------- Documents ----------

@router.post("/documents/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    title: str = Form(...),
    source_type: SourceType = Form(...),
    access_role: str = Form("customer"),
    collection_id: uuid.UUID | None = Form(None),
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    document = Document(
        title=title,
        source_type=source_type,
        access_role=access_role,
        collection_id=collection_id,
        uploaded_by=current_user.id,
        status=DocumentStatus.pending,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    import time
    t0 = time.perf_counter()
    # UploadFile is already a spooled file; stream it to permanent storage so
    # a large upload is not held twice in API-process memory.
    file.file.seek(0)
    saved_path = save_upload(str(document.id), file.filename or "upload", file.file)
    t1 = time.perf_counter()

    document.source_uri = saved_path
    db.commit()

    perf_metrics = {
        "receive_file": 0.0,
        "save_file": t1 - t0,
        "file_size": os.path.getsize(saved_path),
        "total_start": t0,
    }

    # Queue async ingestion (Celery worker picks this up; FR-5)
    try:
        # Pass metrics to celery if possible, but celery tasks args must be serializable.
        ingest_document_task.delay(str(document.id), saved_path, perf_metrics)
    except Exception as celery_err:
        logger.warning(
            "Celery task queueing failed (Redis might be offline). "
            "Falling back to background thread ingestion. Error: %s",
            celery_err,
        )
        t = threading.Thread(
            target=ingest_document_task,
            args=(str(document.id), saved_path, perf_metrics),
            daemon=True,
        )
        t.start()


    record_audit(db, user_id=current_user.id, action="document.upload", entity_type="Document", entity_id=document.id)
    return document


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(
    status_filter: DocumentStatus | None = None,
    collection_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Document)
    # Non-privileged roles only see documents at or below their own access level.
    if current_user.role.name not in ("admin", "manager"):
        query = query.filter(Document.access_role == current_user.role.name)
    if status_filter:
        query = query.filter(Document.status == status_filter)
    if collection_id:
        query = query.filter(Document.collection_id == collection_id)
    return query.order_by(Document.created_at.desc()).all()


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.get("/documents/{document_id}/chunks", response_model=list[ChunkOut])
def get_document_chunks(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    return db.query(Chunk).filter(Chunk.document_id == document_id).order_by(Chunk.chunk_index).all()


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    # Fast bulk delete child rows to bypass ORM cascades and FK constraints
    from app.models import Citation, Embedding, Chunk
    db.query(Citation).filter(Citation.document_id == document_id).delete(synchronize_session=False)
    db.query(Embedding).filter(
        Embedding.chunk_id.in_(db.query(Chunk.id).filter(Chunk.document_id == document_id))
    ).delete(synchronize_session=False)
    db.query(Chunk).filter(Chunk.document_id == document_id).delete(synchronize_session=False)
    db.delete(document)
    record_audit(db, user_id=current_user.id, action="document.delete", entity_type="Document", entity_id=document_id, commit=False)
    db.commit()

    # Delete vectors in a true background thread — does not block the HTTP response.
    doc_id_str = str(document_id)
    t = threading.Thread(target=delete_document_vectors, args=(doc_id_str,), daemon=True)
    t.start()
