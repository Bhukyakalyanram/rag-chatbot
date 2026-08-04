import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models import User, Conversation, Message
from app.models.message import Sender
from app.schemas.chat import ChatRequest, ChatResponse, CitationOut, ConversationOut, MessageOut
from app.services.generation.orchestrator import run_chat_turn

router = APIRouter(tags=["chat"])


import logging
logger = logging.getLogger(__name__)

@router.post("/chat/message", response_model=ChatResponse)
def send_message(payload: ChatRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    logger.info("Received /chat/message payload: %s", payload.model_dump())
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

    if payload.document_ids:
        from app.models.document import Document, DocumentStatus
        docs = db.query(Document).filter(Document.id.in_(payload.document_ids)).all()
        for d in docs:
            if d.status != DocumentStatus.ready:
                raise HTTPException(
                    status_code=400, 
                    detail=f"The attached document '{d.title}' is still processing. Please wait a few seconds and try again."
                )

    result = run_chat_turn(
        db,
        conversation=conversation,
        user=current_user,
        question=payload.message,
        top_k=payload.top_k,
        document_ids=[str(did) for did in payload.document_ids] if payload.document_ids else None,
    )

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
    conversations = query.order_by(Conversation.created_at.desc()).all()

    # Attach a preview (first user message content, truncated) to each conversation
    result = []
    for conv in conversations:
        first_msg = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id, Message.sender == Sender.user)
            .order_by(Message.created_at)
            .first()
        )
        preview = None
        if first_msg:
            preview = first_msg.content[:60] + "…" if len(first_msg.content) > 60 else first_msg.content
        out = ConversationOut.model_validate(conv)
        out.preview = preview
        result.append(out)
    return result


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if current_user.role.name not in ("admin", "manager") and conversation.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your conversation")

    # Explicitly delete dependent records to avoid IntegrityError (Foreign Key violations)
    from app.models import Feedback, Citation
    from sqlalchemy import select
    msg_ids_stmt = select(Message.id).where(Message.conversation_id == conversation_id)
    
    db.query(Feedback).filter(Feedback.message_id.in_(msg_ids_stmt)).delete(synchronize_session=False)
    db.query(Citation).filter(Citation.message_id.in_(msg_ids_stmt)).delete(synchronize_session=False)
    db.query(Message).filter(Message.conversation_id == conversation_id).delete(synchronize_session=False)

    db.query(Conversation).filter(Conversation.id == conversation_id).delete(synchronize_session=False)
    db.commit()


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if current_user.role.name not in ("admin", "manager") and conversation.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your conversation")
    return db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at).all()
