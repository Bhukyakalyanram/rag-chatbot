import sys
sys.path.insert(0, ".")

import requests
from app.core.security import create_access_token
from app.core.database import SessionLocal
from app.models import User, Document

db = SessionLocal()
try:
    user = db.query(User).filter(User.email == "admin@kb-chatbot.com").first()
    token = create_access_token(str(user.id))
    
    document = db.query(Document).filter(Document.title.like("%Kalyanram%")).first()
    doc_id = str(document.id) if document else None
    
    url = "http://localhost:8000/chat/message"
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Query with specific document ID
    payload1 = {
        "message": "what is kalyan mobile number",
        "top_k": 5,
        "document_ids": [doc_id] if doc_id else []
    }
    print("Testing with document_id:", doc_id)
    r1 = requests.post(url, json=payload1, headers=headers)
    print("Response 1:", r1.status_code, r1.text)

    # 2. Query without document IDs
    payload2 = {
        "message": "what is kalyan mobile number",
        "top_k": 5,
        "document_ids": []
    }
    print("\nTesting without document_ids")
    r2 = requests.post(url, json=payload2, headers=headers)
    print("Response 2:", r2.status_code, r2.text)

finally:
    db.close()
