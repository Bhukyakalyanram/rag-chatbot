from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPKMixin, TimestampMixin


class Collection(Base, UUIDPKMixin, TimestampMixin):
    """A logical grouping of documents, e.g. by department or product line."""
    __tablename__ = "collections"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    department: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    documents = relationship("Document", back_populates="collection")

    def __repr__(self) -> str:
        return f"<Collection {self.name}>"
