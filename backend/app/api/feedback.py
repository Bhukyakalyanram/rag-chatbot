import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user, require_role
from app.core.audit import record_audit
from app.models import User, Message, Feedback, Conversation
from app.models.feedback import FeedbackRating
from app.schemas.feedback import FeedbackCreate, FeedbackOut, ReviewQueueItem

router = APIRouter(tags=["feedback"])


@router.post("/feedback", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def submit_feedback(payload: FeedbackCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    message = db.query(Message).filter(Message.id == payload.message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    conversation = db.query(Conversation).filter(Conversation.id == message.conversation_id).first()
    if current_user.role.name not in ("admin", "manager") and conversation.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only give feedback on your own conversation")

    feedback = Feedback(
        message_id=message.id,
        user_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(feedback)

    # Negative feedback surfaces the message for governance review (FR-14),
    # independent of what the guardrail's confidence score said at generation time.
    if payload.rating in (FeedbackRating.incorrect, FeedbackRating.incomplete):
        message.needs_review = True

    db.commit()
    db.refresh(feedback)

    record_audit(db, user_id=current_user.id, action="feedback.submit", entity_type="Message", entity_id=message.id)
    return feedback


@router.get("/feedback/review-queue", response_model=list[ReviewQueueItem])
def review_queue(
    include_reviewed: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    """
    Governance queue (FR-14): bot messages flagged by the guardrail
    (low confidence or no supporting context) or by negative user feedback,
    for a knowledge manager to review and act on.
    """
    negative_count_subq = (
        db.query(Feedback.message_id, func.count(Feedback.id).label("neg_count"))
        .filter(Feedback.rating.in_([FeedbackRating.incorrect, FeedbackRating.incomplete]))
        .group_by(Feedback.message_id)
        .subquery()
    )

    query = (
        db.query(
            Message,
            func.coalesce(negative_count_subq.c.neg_count, 0).label("negative_feedback_count"),
        )
        .outerjoin(negative_count_subq, Message.id == negative_count_subq.c.message_id)
        .filter(Message.needs_review.is_(True))
    )
    if not include_reviewed:
        query = query.filter(Message.reviewed.is_(False))

    rows = query.order_by(Message.created_at.desc()).all()

    results = []
    for m, neg_count in rows:
        prev = db.query(Message).filter(
            Message.conversation_id == m.conversation_id, 
            Message.created_at < m.created_at,
            Message.sender == "user"
        ).order_by(Message.created_at.desc()).first()
        
        results.append(
            ReviewQueueItem(
                message_id=m.id,
                conversation_id=m.conversation_id,
                context_question=prev.content if prev else "",
                content=m.content,
                confidence_score=m.confidence_score,
                reviewed=m.reviewed,
                created_at=m.created_at,
                negative_feedback_count=neg_count,
            )
        )
    return results


@router.post("/feedback/review-queue/{message_id}/resolve", status_code=status.HTTP_204_NO_CONTENT)
def resolve_review_item(
    message_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin", "manager")),
):
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    message.reviewed = True
    record_audit(db, user_id=current_user.id, action="review.resolve", entity_type="Message", entity_id=message_id, commit=False)
    db.commit()
