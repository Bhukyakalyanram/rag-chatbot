"""
Thin wrapper around ChromaDB so ingestion (writes) and retrieval (reads)
share one client/collection and one metadata schema.

Public API:
    upsert_chunk_vector(...)
    upsert_chunk_vectors_batch(...)
    delete_document_vectors(document_id)
    delete_vectors_by_ids(ids)
    query_vectors(query_embedding, n_results, where)
"""
import logging

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings

logger = logging.getLogger(__name__)

_client = None

COLLECTION_NAME = "kb_chunks"


def get_chroma_collection():
    """Return (or lazily create) the shared ChromaDB collection."""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    # Always get the latest collection to avoid cross-process caching issues.
    return _client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


# --------------------------------------------------------------------------
# Internal helper: reset collection on dimension mismatch
# --------------------------------------------------------------------------

def _reset_collection() -> None:
    """Delete and recreate the collection (e.g. after an embedding-dim change)."""
    global _client
    if _client is not None:
        try:
            _client.delete_collection(COLLECTION_NAME)
            logger.warning("ChromaDB collection '%s' deleted due to dimension mismatch.", COLLECTION_NAME)
        except Exception:
            pass


# --------------------------------------------------------------------------
# WRITES
# --------------------------------------------------------------------------

def upsert_chunk_vector(
    *,
    vector_id: str,
    embedding: list[float],
    document_text: str,
    metadata: dict,
) -> None:
    """Upsert a single chunk vector into ChromaDB."""
    collection = get_chroma_collection()
    try:
        collection.upsert(
            ids=[vector_id],
            embeddings=[embedding],
            documents=[document_text],
            metadatas=[metadata],
        )
    except Exception as exc:
        if "InvalidDimensionException" in type(exc).__name__ or "dimensionality" in str(exc):
            logger.warning("ChromaDB dimension mismatch on single upsert. Resetting collection.")
            _reset_collection()
            collection = get_chroma_collection()
            collection.upsert(
                ids=[vector_id],
                embeddings=[embedding],
                documents=[document_text],
                metadatas=[metadata],
            )
        else:
            raise


def upsert_chunk_vectors_batch(
    *,
    ids: list[str],
    embeddings: list[list[float]],
    documents: list[str],
    metadatas: list[dict],
) -> None:
    """Batch-upsert chunk vectors into ChromaDB."""
    if not ids:
        return

    collection = get_chroma_collection()
    try:
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
    except Exception as exc:
        if "InvalidDimensionException" in type(exc).__name__ or "dimensionality" in str(exc):
            logger.warning("ChromaDB dimension mismatch on batch upsert. Resetting collection.")
            _reset_collection()
            collection = get_chroma_collection()
            collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
        else:
            raise


# --------------------------------------------------------------------------
# DELETES
# --------------------------------------------------------------------------

def delete_document_vectors(document_id: str) -> None:
    """Delete all vectors belonging to a given document."""
    try:
        collection = get_chroma_collection()
        collection.delete(where={"document_id": document_id})
        logger.info("Deleted vectors for document %s from ChromaDB.", document_id)
    except Exception:
        logger.warning(
            "Failed to delete vectors for document %s", document_id, exc_info=True
        )


def delete_vectors_by_ids(vector_ids: list[str]) -> None:
    """Delete specific vectors by their IDs (used for orphan cleanup)."""
    if not vector_ids:
        return
    try:
        collection = get_chroma_collection()
        collection.delete(ids=vector_ids)
        logger.info("Deleted %d orphaned vector(s) from ChromaDB.", len(vector_ids))
    except Exception:
        logger.warning(
            "Failed to delete vectors by IDs: %s", vector_ids, exc_info=True
        )


# --------------------------------------------------------------------------
# READS
# --------------------------------------------------------------------------

def query_vectors(
    *,
    query_embedding: list[float],
    n_results: int,
    where: dict | None = None,
) -> dict:
    """
    Semantic search against ChromaDB.

    Returns:
        {
            "ids": [[id1, id2, ...]],
            "documents": [[text1, text2, ...]],
            "metadatas": [[{...}, {...}, ...]],
            "distances": [[dist1, dist2, ...]],
        }

    ChromaDB cosine distance: 0 = identical, 2 = opposite.
    Converts to a 0..1 relevance score in the retriever layer.
    """
    _EMPTY: dict = {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    collection = get_chroma_collection()

    # Guard: if the collection is empty ChromaDB raises ValueError.
    count = collection.count()
    if count == 0:
        logger.warning("ChromaDB collection is empty — no documents have been ingested yet.")
        return _EMPTY

    # Clamp n_results to the actual number of stored vectors to avoid Chroma errors.
    safe_n = min(n_results, count)

    try:
        return collection.query(
            query_embeddings=[query_embedding],
            n_results=safe_n,
            where=where or None,
        )
    except Exception as exc:
        if "InvalidDimensionException" in type(exc).__name__ or "dimensionality" in str(exc):
            logger.warning(
                "ChromaDB query dimension mismatch — embedding provider may have changed. "
                "Reset the collection and re-ingest all documents."
            )
            _reset_collection()
        else:
            logger.error("ChromaDB query failed: %s", exc, exc_info=True)
        return _EMPTY
