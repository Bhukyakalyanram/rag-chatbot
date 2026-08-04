import sys
sys.path.insert(0, ".")

from app.core.database import SessionLocal
from app.models import Conversation, Message, User

db = SessionLocal()
try:
    convs = db.query(Conversation).order_by(Conversation.created_at.desc()).limit(3).all()
    for c in convs:
        user = db.query(User).filter(User.id == c.user_id).first()
        print(f"Conversation {c.id} | User {user.email} | Role {user.role.name}")
        msgs = db.query(Message).filter(Message.conversation_id == c.id).order_by(Message.created_at.asc()).all()
        for m in msgs:
            print(f"  [{m.sender.value}] {m.content}")
        print()
finally:
    db.close()
