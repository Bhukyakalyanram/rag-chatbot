"""Check Chunk ID types in PostgreSQL vs ChromaDB."""
import sys, uuid as _uuid
sys.path.insert(0, ".")

from app.core.database import SessionLocal
from app.models import Chunk

db = SessionLocal()
try:
    chunks = db.query(Chunk).limit(3).all()
    print("Chunk IDs from PostgreSQL:")
    for c in chunks:
        print(f"  type={type(c.id).__name__}  value={c.id!r}")
finally:
    db.close()
