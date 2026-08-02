"""
Orchestrates a single chat turn: retrieve context, apply guardrails,
generate an answer (or refuse), and persist the Message + Citation rows.
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import User, Conversation, Message, Citation
from app.models.message import Sender
from app.services.retrieval.retriever import retrieve
from app.services.generation import guardrails
from app.services.generation.llm_provider import get_llm_provider


@dataclass
class ChatTurnResult:
    message: Message
    citations: list[Citation]
    confidence_score: float
    needs_review: bool
    refused: bool


def run_chat_turn(db: Session, *, conversation: Conversation, user: User, question: str, top_k: int = 5) -> ChatTurnResult:
    # 1. Persist the user's message
    user_message = Message(conversation_id=conversation.id, sender=Sender.user, content=question)
    db.add(user_message)
    db.flush()

    # 2. Retrieve (role-filtered)
    chunks = retrieve(question, user, top_k=top_k)

    # 3. Guardrails: decide whether we have enough grounding to answer
    verdict = guardrails.evaluate(chunks)

    if not verdict.should_answer:
        bot_message = Message(
            conversation_id=conversation.id,
            sender=Sender.bot,
            content=verdict.refusal_reason,
            confidence_score=verdict.confidence_score,
            needs_review=True,
        )
        db.add(bot_message)
        db.commit()
        db.refresh(bot_message)
        return ChatTurnResult(
            message=bot_message, citations=[], confidence_score=verdict.confidence_score,
            needs_review=True, refused=True,
        )

    # 4. Generate a grounded answer
    provider = get_llm_provider()
    answer_text = provider.generate(question, chunks)

    bot_message = Message(
        conversation_id=conversation.id,
        sender=Sender.bot,
        content=answer_text,
        confidence_score=verdict.confidence_score,
        needs_review=verdict.needs_review,
    )
    db.add(bot_message)
    db.flush()

    # 5. Persist citations linking the answer back to its sources (FR-10)
    citations = []
    for chunk in chunks:
        citation = Citation(
            message_id=bot_message.id,
            chunk_id=chunk.chunk_id,
            document_id=chunk.document_id,
            relevance_score=chunk.relevance_score,
        )
        db.add(citation)
        citations.append(citation)

    db.commit()
    db.refresh(bot_message)

    return ChatTurnResult(
        message=bot_message, citations=citations, confidence_score=verdict.confidence_score,
        needs_review=verdict.needs_review, refused=False,
    )
