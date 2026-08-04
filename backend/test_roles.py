import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models import Document, User

def main():
    db = SessionLocal()
    doc = db.query(Document).filter(Document.id == "e9f41902-185a-49a8-8167-70a9e93d5058").first()
    if doc:
        print(f"Document access_role: {doc.access_role}")
    else:
        print("Document not found in DB")
        
    user = db.query(User).first()
    if user:
        print(f"User role: {user.role.name}")

if __name__ == "__main__":
    main()
