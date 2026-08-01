from sqlalchemy import String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import UUIDPKMixin


class Role(Base, UUIDPKMixin):
    """
    Roles: admin, staff, manager, customer.
    `permissions` is a flexible JSON list of permission strings
    (e.g. ["documents:write", "users:manage"]), checked by the
    RBAC dependency in app.core.deps.
    """
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    permissions: Mapped[list] = mapped_column(JSONB, default=list)

    users = relationship("User", back_populates="role")

    def __repr__(self) -> str:
        return f"<Role {self.name}>"
