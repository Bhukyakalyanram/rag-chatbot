import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.feedback import FeedbackRating


class FeedbackCreate(BaseModel):
    message_id: uuid.UUID
    rating: FeedbackRating
    comment: str | None = Field(default=None, max_length=2000)


class FeedbackOut(BaseModel):
    id: uuid.UUID
    message_id: uuid.UUID
    user_id: uuid.UUID
    rating: FeedbackRating
    comment: str | None
    created_at: datetime

    class Config:
        from_attributes = True


class ReviewQueueItem(BaseModel):
    message_id: uuid.UUID
    conversation_id: uuid.UUID
    context_question: str
    content: str
    confidence_score: float | None
    reviewed: bool
    created_at: datetime
    negative_feedback_count: int

    class Config:
        from_attributes = True
