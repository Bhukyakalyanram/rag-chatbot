import uuid
from sqlalchemy import func
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_role
from app.models import User, Message, Citation, Document
from app.models.message import Sender
from app.schemas.analytics import (
    AnalyticsDashboard,
    TopQuestion,
    ContentGap,
    QualityTrendPoint,
    DocumentUsage,
    EscalationTrendPoint,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=AnalyticsDashboard)
def get_analytics_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    # 1. Top Questions: Group by exact user queries
    top_q_rows = (
        db.query(Message.content, func.count(Message.id).label("cnt"))
        .filter(Message.sender == Sender.user)
        .group_by(Message.content)
        .order_by(func.count(Message.id).desc())
        .limit(10)
        .all()
    )
    top_questions = [TopQuestion(question=row[0], count=row[1]) for row in top_q_rows]

    # 2. Content Gaps: Bot messages with needs_review = True and no citations (guardrail refusal)
    # Get all citation message IDs to filter out bot messages with citations
    citation_message_ids_subq = db.query(Citation.message_id).subquery()
    bot_refusals = (
        db.query(Message)
        .filter(
            Message.sender == Sender.bot,
            Message.needs_review == True,
            ~Message.id.in_(citation_message_ids_subq),
        )
        .order_by(Message.created_at.desc())
        .limit(10)
        .all()
    )

    content_gaps = []
    for bot_msg in bot_refusals:
        # Find the immediately preceding user message in the same conversation
        user_msg = (
            db.query(Message)
            .filter(
                Message.conversation_id == bot_msg.conversation_id,
                Message.sender == Sender.user,
                Message.created_at < bot_msg.created_at,
            )
            .order_by(Message.created_at.desc())
            .first()
        )
        if user_msg:
            content_gaps.append(
                ContentGap(
                    question=user_msg.content,
                    bot_response=bot_msg.content,
                    created_at=bot_msg.created_at,
                )
            )

    # 3. Answer Quality Trend: average confidence score by day
    quality_trend_rows = (
        db.query(
            func.date(Message.created_at).label("day"),
            func.avg(Message.confidence_score).label("avg_conf"),
        )
        .filter(Message.sender == Sender.bot, Message.confidence_score.isnot(None))
        .group_by(func.date(Message.created_at))
        .order_by(func.date(Message.created_at).asc())
        .all()
    )
    quality_trend = [
        QualityTrendPoint(
            date=str(row[0]),
            avg_confidence=round(row[1], 4) if row[1] is not None else None,
        )
        for row in quality_trend_rows
    ]

    # 4. Document Usage: document citation frequency
    doc_usage_rows = (
        db.query(
            Citation.document_id, Document.title, func.count(Citation.id).label("cnt")
        )
        .join(Document, Citation.document_id == Document.id)
        .group_by(Citation.document_id, Document.title)
        .order_by(func.count(Citation.id).desc())
        .all()
    )
    document_usage = [
        DocumentUsage(document_id=row[0], title=row[1], citation_count=row[2])
        for row in doc_usage_rows
    ]

    # 5. Escalation/Review Trend: total needs_review over time and resolution rate
    escalation_rows = (
        db.query(
            func.date(Message.created_at).label("day"),
            func.count(Message.id).label("total_needs_review"),
            func.sum(func.case((Message.reviewed == True, 1), else_=0)).label("resolved"),
        )
        .filter(Message.sender == Sender.bot, Message.needs_review == True)
        .group_by(func.date(Message.created_at))
        .order_by(func.date(Message.created_at).asc())
        .all()
    )
    escalation_trend = []
    for row in escalation_rows:
        day = str(row[0])
        total = row[1] or 0
        resolved = row[2] or 0
        rate = round(resolved / total, 4) if total > 0 else 0.0
        escalation_trend.append(
            EscalationTrendPoint(
                date=day,
                total_needs_review=total,
                resolved=resolved,
                resolution_rate=rate,
            )
        )

    return AnalyticsDashboard(
        top_questions=top_questions,
        content_gaps=content_gaps,
        quality_trend=quality_trend,
        document_usage=document_usage,
        escalation_trend=escalation_trend,
    )
