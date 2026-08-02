import enum
import uuid

from sqlalchemy import Text, ForeignKey, Enum, Float, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPKMixin, TimestampMixin


class Sender(str, enum.Enum):
    user = "user"
    bot = "bot"


class Message(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    conversation = relationship("Conversation", back_populates="messages")

    sender: Mapped[Sender] = mapped_column(Enum(Sender), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # Only set for bot messages (Phase 6: generation + guardrails)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False)

    citations = relationship("Citation", back_populates="message", cascade="all, delete-orphan")
    feedback_entries = relationship("Feedback", back_populates="message", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Message {self.sender} in {self.conversation_id}>"
