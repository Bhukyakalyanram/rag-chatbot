"""
Test retrieval with the exact document id from the actual request.
"""
import sys
sys.path.insert(0, ".")

from app.services.retrieval.retriever import retrieve

class MockRole:
    name = "admin"

class MockUser:
    id = "test-user-id"
    role = MockRole()

DOC_ID = "e1a4bb71-bb68-42f8-afbd-5fd25983b011"
QUERY = "explain the python oop"

user = MockUser()

print("--- With document_ids filter ---")
chunks = retrieve(QUERY, user, top_k=5, document_ids=[DOC_ID])
print(f"Chunks returned: {len(chunks)}")
for c in chunks:
    print(f"  score={c.relevance_score}  title={c.document_title}  id={c.chunk_id[:8]}")

print()
print("--- Without document_ids filter ---")
chunks2 = retrieve(QUERY, user, top_k=5)
print(f"Chunks returned: {len(chunks2)}")
for c in chunks2:
    print(f"  score={c.relevance_score}  doc_id={c.document_id[:8]}  id={c.chunk_id[:8]}")
