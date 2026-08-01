import enum
import uuid

from sqlalchemy import Text, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPKMixin, TimestampMixin


class FeedbackRating(str, enum.Enum):
    helpful = "helpful"
    incorrect = "incorrect"
    incomplete = "incomplete"


class Feedback(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "feedback"

    message_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("messages.id"), nullable=False)
    message = relationship("Message", back_populates="feedback_entries")

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="feedback_entries")

    rating: Mapped[FeedbackRating] = mapped_column(Enum(FeedbackRating), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<Feedback {self.rating} on {self.message_id}>"
