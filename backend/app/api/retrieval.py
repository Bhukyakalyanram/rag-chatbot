from fastapi import APIRouter, Depends

from app.core.deps import get_current_user
from app.models import User
from app.schemas.retrieval import SearchRequest, SearchResponse, SearchResultItem
from app.services.retrieval.retriever import retrieve

router = APIRouter(prefix="/retrieval", tags=["retrieval"])


@router.post("/search", response_model=SearchResponse)
def search(payload: SearchRequest, current_user: User = Depends(get_current_user)):
    """
    Exposes raw retrieval (no generation) so retrieval quality and RBAC
    filtering can be inspected/tested independently of the LLM layer.
    """
    chunks = retrieve(payload.query, current_user, top_k=payload.top_k)
    return SearchResponse(results=[
        SearchResultItem(
            chunk_id=c.chunk_id,
            document_id=c.document_id,
            document_title=c.document_title,
            content=c.content,
            relevance_score=c.relevance_score,
        ) for c in chunks
    ])
