import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.conversation import ConversationStatus
from app.models.message import Sender


class ChatRequest(BaseModel):
    conversation_id: uuid.UUID | None = None
    message: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[uuid.UUID] | None = None  # when set, retrieval is scoped to these docs only


class CitationOut(BaseModel):
    document_id: uuid.UUID
    chunk_id: uuid.UUID
    relevance_score: float

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message_id: uuid.UUID
    answer: str
    confidence_score: float
    needs_review: bool
    refused: bool
    citations: list[CitationOut]


class MessageOut(BaseModel):
    id: uuid.UUID
    sender: Sender
    content: str
    confidence_score: float | None
    created_at: datetime

    class Config:
        from_attributes = True


class ConversationOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    channel: str
    status: ConversationStatus
    created_at: datetime
    preview: str | None = None   # first user message, truncated — populated by the API

    class Config:
        from_attributes = True
