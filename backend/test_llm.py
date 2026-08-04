import sys
import os
sys.path.insert(0, ".")

from app.core.database import SessionLocal
from app.models import Document
from app.services.retrieval.retriever import retrieve
from app.services.generation.llm_provider import get_llm_provider

db = SessionLocal()
try:
    document = db.query(Document).first()
    DOC_ID = str(document.id)
    
    QUESTION = "Where did Kalyan intern and what did he do?"

    class MockRole:
        name = "admin"

    class MockUser:
        id = "1"
        role = MockRole()

    user = MockUser()
    chunks = retrieve(QUESTION, user, top_k=5, document_ids=[DOC_ID])

    print("\n9. Verify LLM Inference (Ollama)")
    provider = get_llm_provider()
    print(f"   -> Calling {type(provider).__name__}.generate()...")
    answer = provider.generate(QUESTION, chunks)
    print("   -> LLM Answer:")
    print("=" * 60)
    print(answer)
    print("=" * 60)

finally:
    db.close()
