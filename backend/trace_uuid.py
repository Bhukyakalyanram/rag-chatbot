"""
Test that the orchestrator's UUID lookup works correctly for retrieved chunks.
"""
import sys
import uuid
sys.path.insert(0, ".")

from app.core.database import SessionLocal
from app.models import Chunk
from app.services.retrieval.vector_store import get_chroma_collection, query_vectors
from app.services.embeddings import get_embedding_provider, CohereEmbeddingProvider

DOC_ID = "e1a4bb71-bb68-42f8-afbd-5fd25983b011"
QUERY = "explain the python oop"

provider = get_embedding_provider()
if isinstance(provider, CohereEmbeddingProvider):
    vec = provider.embed([QUERY], input_type="search_query")[0]
else:
    vec = provider.embed([QUERY])[0]

where = {
    "$and": [
        {"access_role": {"$in": ["customer", "staff", "manager", "admin"]}},
        {"document_id": {"$in": [DOC_ID]}},
    ]
}
results = query_vectors(query_embedding=vec, n_results=5, where=where)
ids = results.get("ids", [[]])[0]

print("=== ORCHESTRATOR UUID LOOKUP ===")
print(f"Retrieved {len(ids)} chunk IDs from ChromaDB")
print()

db = SessionLocal()
try:
    for chunk_id_str in ids:
        print(f"chunk_id string : {chunk_id_str}")
        # This is EXACTLY what the orchestrator now does
        try:
            chunk_uuid = uuid.UUID(chunk_id_str)
            print(f"chunk_uuid      : {chunk_uuid}")
        except Exception as e:
            print(f"UUID parse FAILED: {e}")
            continue

        exists = db.query(Chunk).filter(Chunk.id == chunk_uuid).first()
        if exists:
            print(f"PostgreSQL      : FOUND ✓ (doc={exists.document_id})")
        else:
            print(f"PostgreSQL      : NOT FOUND ✗ — would be treated as ORPHAN")
        print()
finally:
    db.close()
