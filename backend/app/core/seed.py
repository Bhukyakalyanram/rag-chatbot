"""
Seed baseline data: the four roles required by the RBAC model, and one
default admin user so you have a way to log in on a fresh database.

Run with: python -m app.core.seed   (from the backend/ directory, with
DATABASE_URL pointing at a migrated database)
"""
from app.core.database import SessionLocal
from app.models import Role, User

DEFAULT_ROLES = [
    {"name": "admin", "permissions": ["*"]},
    {"name": "manager", "permissions": ["documents:read", "documents:write", "analytics:read", "feedback:review"]},
    {"name": "staff", "permissions": ["documents:read", "chat:use", "feedback:submit"]},
    {"name": "customer", "permissions": ["chat:use", "feedback:submit"]},
]


def seed():
    db = SessionLocal()
    try:
        role_map = {}
        for r in DEFAULT_ROLES:
            existing = db.query(Role).filter_by(name=r["name"]).first()
            if not existing:
                existing = Role(name=r["name"], permissions=r["permissions"])
                db.add(existing)
                db.flush()
            role_map[r["name"]] = existing

        admin_email = "admin@kb-chatbot.local"
        if not db.query(User).filter_by(email=admin_email).first():
            # Password hashing utility lands in Phase 3 (Auth); using a
            # placeholder marker here so Phase 3 can re-hash it properly.
            from app.core.security import hash_password
            db.add(User(
                name="Default Admin",
                email=admin_email,
                password_hash=hash_password("ChangeMe123!"),
                role_id=role_map["admin"].id,
                is_active=True,
            ))

        db.commit()
        print("Seed complete: roles =", [r["name"] for r in DEFAULT_ROLES], "| admin =", admin_email)
    finally:
        db.close()


if __name__ == "__main__":
    seed()
