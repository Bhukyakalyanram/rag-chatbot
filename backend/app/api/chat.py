import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models import User, Conversation, Message
from app.schemas.chat import ChatRequest, ChatResponse, CitationOut, ConversationOut, MessageOut
from app.services.generation.orchestrator import run_chat_turn

router = APIRouter(tags=["chat"])


@router.post("/chat/message", response_model=ChatResponse)
def send_message(payload: ChatRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if payload.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id, Conversation.user_id == current_user.id
        ).first()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(user_id=current_user.id, channel="web")
        db.add(conversation)
        db.flush()

    result = run_chat_turn(db, conversation=conversation, user=current_user, question=payload.message, top_k=payload.top_k)

    return ChatResponse(
        conversation_id=conversation.id,
        message_id=result.message.id,
        answer=result.message.content,
        confidence_score=result.confidence_score,
        needs_review=result.needs_review,
        refused=result.refused,
        citations=[CitationOut.model_validate(c) for c in result.citations],
    )


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Conversation)
    if current_user.role.name not in ("admin", "manager"):
        query = query.filter(Conversation.user_id == current_user.id)
    return query.order_by(Conversation.created_at.desc()).all()


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if current_user.role.name not in ("admin", "manager") and conversation.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your conversation")
    return db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at).all()
