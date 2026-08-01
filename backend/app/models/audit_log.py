import uuid

from sqlalchemy import String, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone

from app.core.database import Base
from app.models.base import UUIDPKMixin


class AuditLog(Base, UUIDPKMixin):
    """Immutable record of sensitive actions (login, role change, document
    delete, restricted-doc access, etc.) for compliance/traceability."""
    __tablename__ = "audit_logs"

    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="audit_logs")

    action: Mapped[str] = mapped_column(String(100), nullable=False)       # e.g. "document.delete"
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. "Document"
    entity_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} on {self.entity_type}:{self.entity_id}>"
