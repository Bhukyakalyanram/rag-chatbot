import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models import User, Conversation
from app.services.generation.orchestrator import run_chat_turn

def main():
    db = SessionLocal()
    user = db.query(User).first()
    
    # Create a dummy conversation
    conversation = Conversation(user_id=user.id, channel="test")
    db.add(conversation)
    db.flush()
    
    question = "explain about the python oop"
    doc_id = "e1a4bb71-bb68-42f8-afbd-5fd25983b011"  # Python_OOP_Notes.pdf
    
    print(f"Testing chat turn for user {user.id}, role {user.role.name}...")
    
    result = run_chat_turn(
        db=db,
        conversation=conversation,
        user=user,
        question=question,
        top_k=5,
        document_ids=[doc_id]
    )
    
    print("----- RESULT -----")
    print(f"Refused: {result.refused}")
    print(f"Needs Review: {result.needs_review}")
    print(f"Confidence: {result.confidence_score}")
    print(f"Citations count: {len(result.citations)}")
    print("Answer:")
    print(result.message.content)

if __name__ == "__main__":
    main()
