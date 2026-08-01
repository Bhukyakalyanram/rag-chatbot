"""Small helper to write AuditLog rows from any router."""
from sqlalchemy.orm import Session

from app.models import AuditLog


def record_audit(db: Session, *, user_id, action: str, entity_type: str, entity_id=None, commit: bool = True):
    log = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
    )
    db.add(log)
    if commit:
        db.commit()
    return log
