from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_role
from app.models import User, Document, Conversation, Feedback, Message
from app.models.document import DocumentStatus

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(require_role("admin", "manager"))):
    return {
        "total_users": db.query(User).count(),
        "total_documents": db.query(Document).count(),
        "documents_ready": db.query(Document).filter(Document.status == DocumentStatus.ready).count(),
        "documents_processing": db.query(Document).filter(Document.status == DocumentStatus.processing).count(),
        "documents_failed": db.query(Document).filter(Document.status == DocumentStatus.failed).count(),
        "total_conversations": db.query(Conversation).count(),
        "total_messages": db.query(Message).count(),
        "messages_needing_review": db.query(Message).filter(Message.needs_review.is_(True), Message.reviewed.is_(False)).count(),
        "total_feedback": db.query(Feedback).count(),
    }
