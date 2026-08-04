import sys
sys.path.insert(0, ".")

import asyncio
from app.core.database import SessionLocal
from app.models import User, Document
from app.schemas.chat import ChatRequest
from app.api.chat import send_message

async def main():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "admin@kb-chatbot.com").first()
        
        document = db.query(Document).filter(Document.title.like("%Kalyanram%")).first()
        doc_id = document.id if document else None
        
        print("Testing with document_id:", doc_id)
        
        # 1. Query with specific document ID
        payload1 = ChatRequest(
            message="what is kalyan mobile number",
            top_k=5,
            document_ids=[doc_id] if doc_id else []
        )
        
        try:
            r1 = send_message(payload=payload1, db=db, current_user=user)
            print("Response 1:", r1)
        except Exception as e:
            print("Error 1:", e)

    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(main())
