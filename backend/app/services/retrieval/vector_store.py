"""
Thin wrapper around ChromaDB so ingestion (writes) and retrieval (reads)
share one client/collection and one metadata schema.
"""
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings

_client = None
_collection = None

COLLECTION_NAME = "kb_chunks"


def get_chroma_collection():
    global _client, _collection
    if _collection is not None:
        return _collection

    _client = chromadb.PersistentClient(
        path=settings.CHROMA_PERSIST_DIR,
        settings=ChromaSettings(anonymized_telemetry=False),
    )
    _collection = _client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )
    return _collection


def upsert_chunk_vector(*, vector_id: str, embedding: list[float], document_text: str, metadata: dict):
    """metadata should include: document_id, chunk_id, access_role, department, product, source_type"""
    collection = get_chroma_collection()
    collection.upsert(
        ids=[vector_id],
        embeddings=[embedding],
        documents=[document_text],
        metadatas=[metadata],
    )


def delete_document_vectors(document_id: str):
    collection = get_chroma_collection()
    collection.delete(where={"document_id": document_id})


def query_vectors(*, query_embedding: list[float], n_results: int, where: dict | None = None):
    collection = get_chroma_collection()
    return collection.query(
        query_embeddings=[query_embedding],
        n_results=n_results,
        where=where or None,
    )
