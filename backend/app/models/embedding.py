import uuid

from sqlalchemy import String, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPKMixin, TimestampMixin


class Embedding(Base, UUIDPKMixin, TimestampMixin):
    """
    Pointer to a chunk's vector in the vector database (ChromaDB/Pinecone).
    The actual float vector lives in the vector store, not Postgres;
    `vector_ref` is the id used to look it up there.
    """
    __tablename__ = "embeddings"

    chunk_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("chunks.id"), nullable=False, unique=True
    )
    chunk = relationship("Chunk", back_populates="embedding")

    vector_ref: Mapped[str] = mapped_column(String(255), nullable=False)  # id in vector DB
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. text-embedding-3-small

    def __repr__(self) -> str:
        return f"<Embedding chunk={self.chunk_id} model={self.model_name}>"
