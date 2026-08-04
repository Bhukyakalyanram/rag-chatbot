import uuid
from datetime import datetime
from pydantic import BaseModel


class TopQuestion(BaseModel):
    question: str
    count: int

    class Config:
        from_attributes = True


class ContentGap(BaseModel):
    question: str
    bot_response: str
    created_at: datetime

    class Config:
        from_attributes = True


class QualityTrendPoint(BaseModel):
    date: str
    avg_confidence: float | None

    class Config:
        from_attributes = True


class DocumentUsage(BaseModel):
    document_id: uuid.UUID
    title: str
    citation_count: int

    class Config:
        from_attributes = True


class EscalationTrendPoint(BaseModel):
    date: str
    total_needs_review: int
    resolved: int
    resolution_rate: float

    class Config:
        from_attributes = True


class AnalyticsDashboard(BaseModel):
    top_questions: list[TopQuestion]
    content_gaps: list[ContentGap]
    quality_trend: list[QualityTrendPoint]
    document_usage: list[DocumentUsage]
    escalation_trend: list[EscalationTrendPoint]
