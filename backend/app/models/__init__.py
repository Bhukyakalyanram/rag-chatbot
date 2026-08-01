"""
Import every model here so that Base.metadata is fully populated —
required for Alembic's autogenerate to see all tables.
"""
from app.models.role import Role
from app.models.user import User
from app.models.collection import Collection
from app.models.document import Document, SourceType, DocumentStatus
from app.models.chunk import Chunk
from app.models.embedding import Embedding
from app.models.conversation import Conversation, ConversationStatus
from app.models.message import Message, Sender
from app.models.citation import Citation
from app.models.feedback import Feedback, FeedbackRating
from app.models.audit_log import AuditLog

__all__ = [
    "Role", "User", "Collection", "Document", "SourceType", "DocumentStatus",
    "Chunk", "Embedding", "Conversation", "ConversationStatus", "Message", "Sender",
    "Citation", "Feedback", "FeedbackRating", "AuditLog",
]
