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
from app.services.retrieval.vector_store import upsert_chunk_vectors_batch

logger = logging.getLogger(__name__)


import time

def process_document(document_id: str, file_bytes: bytes, perf_metrics: dict = None) -> None:
    if perf_metrics is None:
        perf_metrics = {}

    db = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if document is None:
            logger.error("process_document: document %s not found", document_id)
            return

        document.status = DocumentStatus.processing
        db.commit()

        try:
            t_start = time.perf_counter()
            text = extract_text(file_bytes, document.source_type)
            t_extract = time.perf_counter() - t_start

            t_start = time.perf_counter()
            pieces = chunk_text(text)
            t_chunk = time.perf_counter() - t_start

            if not pieces:
                document.status = DocumentStatus.failed
                db.commit()
                logger.warning("process_document: no extractable text for %s", document_id)
                return

            provider = get_embedding_provider()
            
            t_start = time.perf_counter()
            vectors = provider.embed(pieces)
            t_embed = time.perf_counter() - t_start

            import uuid
            import concurrent.futures

            chunk_dicts = []
            embedding_dicts = []
            
            ids = []
            documents = []
            metadatas = []

            for idx, piece in enumerate(pieces):
                chunk_id = uuid.uuid4()
                chunk_dicts.append({
                    "id": chunk_id,
                    "document_id": document.id,
                    "content": piece,
                    "chunk_index": idx,
                    "chunk_metadata": {}
                })
                
                embedding_dicts.append({
                    "id": uuid.uuid4(),
                    "chunk_id": chunk_id,
                    "vector_ref": str(chunk_id),
                    "model_name": type(provider).__name__,
                })
                
                ids.append(str(chunk_id))
                documents.append(piece)
                metadatas.append({
                    "document_id": str(document.id),
                    "chunk_id": str(chunk_id),
                    "access_role": document.access_role,
                    "source_type": document.source_type.value,
                    "document_title": document.title,
                })

            t_chroma = 0.0
            t_neon = 0.0
            
            def chroma_insert():
                nonlocal t_chroma
                t0 = time.perf_counter()
                upsert_chunk_vectors_batch(
                    ids=ids,
                    embeddings=vectors,
                    documents=documents,
                    metadatas=metadatas,
                )
                t_chroma = time.perf_counter() - t0
                
            def neon_commit():
                nonlocal t_neon
                t0 = time.perf_counter()
                db.bulk_insert_mappings(Chunk, chunk_dicts)
                db.bulk_insert_mappings(Embedding, embedding_dicts)
                document.status = DocumentStatus.ready
                db.commit()
                t_neon = time.perf_counter() - t0
                
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                f_chroma = executor.submit(chroma_insert)
                f_neon = executor.submit(neon_commit)
                f_chroma.result()
                f_neon.result()

            logger.info("process_document: %s ready with %d chunks", document_id, len(pieces))

            # --- Print Profiling Report ---
            total_time = (time.perf_counter() - perf_metrics.get("total_start", time.perf_counter())) if "total_start" in perf_metrics else 0.0
            
            # Simple fallback for metrics if called directly
            recv_time = perf_metrics.get("receive_file", 0.0)
            save_time = perf_metrics.get("save_file", 0.0)
            f_size = perf_metrics.get("file_size", len(file_bytes))
            
            stages = {
                "Receive File": recv_time,
                "Save File": save_time,
                "Extract Text": t_extract,
                "Clean Text": 0.0, # Wrapped in extract
                "Chunking": t_chunk,
                "Embedding": t_embed,
                "Chroma Insert": t_chroma,
                "Neon Insert": t_neon
            }
            slowest_stage = max(stages, key=stages.get)
            slowest_pct = (stages[slowest_stage] / total_time * 100) if total_time > 0 else 0
            
            import fitz
            try:
                pages = len(fitz.open("pdf", file_bytes)) if document.source_type.value == "pdf" else "N/A"
            except Exception:
                pages = "N/A"

            report = f"""
==================================================
UPLOAD PERFORMANCE REPORT
==================================================
File Size                 : {f_size / (1024 * 1024):.2f} MB
Pages                     : {pages}
Characters                : {len(text):,}
Chunks                    : {len(pieces):,}

Receive File              : {recv_time:.2f} sec
Save File                 : {save_time:.2f} sec
Extract Text              : {t_extract:.2f} sec
Chunking                  : {t_chunk:.2f} sec
Embedding                 : {t_embed:.2f} sec
Chroma Insert             : {t_chroma:.2f} sec
Neon Insert               : {t_neon:.2f} sec

Total Processing Time     : {total_time:.2f} sec

Slowest Stage             : {slowest_stage} ({slowest_pct:.1f}%)
==================================================
"""
            print(report)

        except Exception:
            db.rollback()
            document.status = DocumentStatus.failed
            db.commit()
            logger.exception("process_document: failed for %s", document_id)
    finally:
        db.close()
