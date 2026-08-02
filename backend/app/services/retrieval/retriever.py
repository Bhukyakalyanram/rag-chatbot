"""
Retrieval layer (Phase 5): embeds the user's question and performs a
role-filtered semantic search against the vector store (FR-6, FR-7, FR-8).
"""
from dataclasses import dataclass

from app.models import User
from app.services.embeddings import get_embedding_provider
from app.services.retrieval.vector_store import query_vectors

# Role hierarchy: a user may retrieve documents whose access_role is at or
# below their own rank (admin/manager can see everything; customers only
# see customer-facing content).
ROLE_RANK = {"customer": 0, "staff": 1, "manager": 2, "admin": 3}


@dataclass
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_title: str
    content: str
    relevance_score: float  # 0..1, higher is better (converted from distance)


def _allowed_access_roles(user: User) -> list[str]:
    user_rank = ROLE_RANK.get(user.role.name, 0)
    return [role for role, rank in ROLE_RANK.items() if rank <= user_rank]


def retrieve(query: str, user: User, top_k: int = 5) -> list[RetrievedChunk]:
    provider = get_embedding_provider()
    query_vector = provider.embed([query])[0]

    where = {"access_role": {"$in": _allowed_access_roles(user)}}
    results = query_vectors(query_embedding=query_vector, n_results=top_k, where=where)

    chunks: list[RetrievedChunk] = []
    ids = results.get("ids", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for chunk_id, content, meta, distance in zip(ids, documents, metadatas, distances):
        # Chroma cosine "distance" is 0 (identical) to 2 (opposite); convert
        # to an intuitive 0..1 relevance score.
        relevance = max(0.0, 1.0 - (distance / 2.0))
        chunks.append(RetrievedChunk(
            chunk_id=chunk_id,
            document_id=meta.get("document_id"),
            document_title=meta.get("document_title", "Untitled"),
            content=content,
            relevance_score=round(relevance, 4),
        ))
    return chunks
