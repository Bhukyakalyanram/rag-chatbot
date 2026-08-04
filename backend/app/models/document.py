import enum
import uuid

from sqlalchemy import String, ForeignKey, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPKMixin, TimestampMixin


class SourceType(str, enum.Enum):
    pdf = "pdf"
    docx = "docx"
    web = "web"
    markdown = "markdown"
    faq = "faq"


class DocumentStatus(str, enum.Enum):
    pending = "pending"       # uploaded, not yet processed
    processing = "processing" # ingestion job running
    ready = "ready"           # chunked + embedded, searchable
    failed = "failed"


class Document(Base, UUIDPKMixin, TimestampMixin):
    __tablename__ = "documents"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType), nullable=False)
    source_uri: Mapped[str | None] = mapped_column(String(500), nullable=True)  # S3 key or source URL

    # Access control: which role is required to retrieve this document's chunks
    access_role: Mapped[str] = mapped_column(String(50), default="customer")

    status: Mapped[DocumentStatus] = mapped_column(Enum(DocumentStatus), default=DocumentStatus.pending)
    version: Mapped[int] = mapped_column(Integer, default=1)

    collection_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("collections.id"), nullable=True)
    collection = relationship("Collection", back_populates="documents")

    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    uploaded_by_user = relationship("User", back_populates="documents")

    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
    citations = relationship("Citation", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Document {self.title} ({self.status})>"
