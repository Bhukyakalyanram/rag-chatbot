import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models import Chunk
import uuid

def main():
    db = SessionLocal()
    c_id = "6d2a4531-8d7f-44ad-9ee9-d0b3f8c91e17"
    chunk = db.query(Chunk).filter(Chunk.id == c_id).first()
    print("Chunk found using string:", chunk is not None)
    
    chunk2 = db.query(Chunk).filter(Chunk.id == uuid.UUID(c_id)).first()
    print("Chunk found using UUID:", chunk2 is not None)
    
    all_chunks = db.query(Chunk).count()
    print("Total chunks in DB:", all_chunks)

if __name__ == "__main__":
    main()
