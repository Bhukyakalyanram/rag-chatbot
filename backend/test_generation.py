import sys
sys.path.insert(0, ".")

from app.services.generation.llm_provider import get_llm_provider
from app.services.retrieval.retriever import retrieve
from app.models.user import User, UserRole

# Mock user with admin role
class MockRole:
    name = "admin"

class MockUser:
    id = "1"
    role = MockRole()

user = MockUser()
question = "kaalyan mail"
print(f"Question: {question}")

chunks = retrieve(question, user)
print(f"Retrieved {len(chunks)} chunks.")
if chunks:
    print(f"Top chunk score: {chunks[0].relevance_score}")

provider = get_llm_provider()
print(f"Provider: {type(provider).__name__}")
answer = provider.generate(question, chunks)
print("\n--- Answer ---")
print(answer)
