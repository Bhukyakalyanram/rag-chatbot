import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.models.document import SourceType, DocumentStatus


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    department: str | None = None
    product: str | None = None
    description: str | None = None


class CollectionOut(BaseModel):
    id: uuid.UUID
    name: str
    department: str | None
    product: str | None
    description: str | None

    class Config:
        from_attributes = True


class DocumentOut(BaseModel):
    id: uuid.UUID
    title: str
    source_type: SourceType
    access_role: str
    status: DocumentStatus
    version: int
    collection_id: uuid.UUID | None
    uploaded_by: uuid.UUID
    created_at: datetime

    class Config:
        from_attributes = True


class ChunkOut(BaseModel):
    id: uuid.UUID
    chunk_index: int
    content: str

    class Config:
        from_attributes = True
