"""
Orchestrates the full ingestion flow for a single document:
extract text -> chunk -> embed -> persist Chunk/Embedding rows -> upsert
vectors into the vector store -> flip Document.status.

Called synchronously by the Celery task in app/workers/tasks.py, and can
also be called directly (e.g. in tests) without a running worker.
"""
import logging

from app.core.database import SessionLocal
from app.models import Document, Chunk, Embedding
from app.models.document import DocumentStatus
from app.services.ingestion.extract import extract_text
from app.services.ingestion.chunking import chunk_text
from app.services.embeddings import get_embedding_provider
from app.services.retrieval.vector_store import upsert_chunk_vector

logger = logging.getLogger(__name__)


def process_document(document_id: str, file_bytes: bytes) -> None:
    db = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if document is None:
            logger.error("process_document: document %s not found", document_id)
            return

        document.status = DocumentStatus.processing
        db.commit()

        try:
            text = extract_text(file_bytes, document.source_type)
            pieces = chunk_text(text)

            if not pieces:
                document.status = DocumentStatus.failed
                db.commit()
                logger.warning("process_document: no extractable text for %s", document_id)
                return

            provider = get_embedding_provider()
            vectors = provider.embed(pieces)

            for idx, (piece, vector) in enumerate(zip(pieces, vectors)):
                chunk = Chunk(document_id=document.id, content=piece, chunk_index=idx, chunk_metadata={})
                db.add(chunk)
                db.flush()  # get chunk.id before embedding row / vector upsert

                embedding_row = Embedding(
                    chunk_id=chunk.id,
                    vector_ref=str(chunk.id),
                    model_name=type(provider).__name__,
                )
                db.add(embedding_row)

                upsert_chunk_vector(
                    vector_id=str(chunk.id),
                    embedding=vector,
                    document_text=piece,
                    metadata={
                        "document_id": str(document.id),
                        "chunk_id": str(chunk.id),
                        "access_role": document.access_role,
                        "source_type": document.source_type.value,
                        "document_title": document.title,
                    },
                )

            document.status = DocumentStatus.ready
            db.commit()
            logger.info("process_document: %s ready with %d chunks", document_id, len(pieces))

        except Exception:
            db.rollback()
            document.status = DocumentStatus.failed
            db.commit()
            logger.exception("process_document: failed for %s", document_id)
    finally:
        db.close()
