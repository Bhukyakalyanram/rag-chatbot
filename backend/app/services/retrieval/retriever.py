"""
Retrieval layer: embeds the user's question and performs a
role-filtered semantic search against the ChromaDB vector store.

Role hierarchy: a user may retrieve documents whose access_role is at or
below their own rank (admin/manager can see everything; customers only
see customer-facing content).
"""
import logging
from dataclasses import dataclass

from app.models import User
from app.services.embeddings import CohereEmbeddingProvider, get_embedding_provider
from app.services.retrieval.vector_store import query_vectors

logger = logging.getLogger(__name__)

ROLE_RANK = {"customer": 0, "staff": 1, "manager": 2, "admin": 3}


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    content: str
    relevance_score: float  # 0..1, higher is better


def _allowed_access_roles(user: User) -> list[str]:
    user_rank = ROLE_RANK.get(user.role.name, 0)
    return [role for role, rank in ROLE_RANK.items() if rank <= user_rank]


def retrieve(
    query: str,
    user: User,
    top_k: int = 8,
    document_ids: list[str] | None = None,
) -> list[RetrievedChunk]:
    provider = get_embedding_provider()

    # Cohere requires a different input_type for query vs. document embeddings
    # so that the model can optimise its representation accordingly.
    if isinstance(provider, CohereEmbeddingProvider):
        query_vector = provider.embed([query], input_type="search_query")[0]
    else:
        query_vector = provider.embed([query])[0]

    role_filter = {"access_role": {"$in": _allowed_access_roles(user)}}

    if document_ids:
        where: dict = {
            "$and": [
                role_filter,
                {"document_id": {"$in": document_ids}},
            ]
        }
    else:
        where = role_filter

    results = query_vectors(query_embedding=query_vector, n_results=top_k, where=where)

    chunks: list[RetrievedChunk] = []
    ids = results.get("ids", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for chunk_id, content, meta, distance in zip(ids, documents, metadatas, distances):
        # ChromaDB cosine distance is 0 (identical) to 2 (opposite).
        # Convert to intuitive 0..1 relevance score.
        relevance = max(0.0, 1.0 - (distance / 2.0))
        chunks.append(
            RetrievedChunk(
                chunk_id=chunk_id,
                document_id=meta.get("document_id", ""),
                document_title=meta.get("document_title", "Untitled"),
                content=content,
                relevance_score=round(relevance, 4),
            )
        )

    logger.info(
        "Retrieval for query=%r returned %d chunks (top_score=%.4f)",
        query[:60],
        len(chunks),
        chunks[0].relevance_score if chunks else 0.0,
    )

    return chunks
