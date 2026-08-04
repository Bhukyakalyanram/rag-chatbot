"""
Deep-trace the exact retrieval path used during a real chat request.
Simulates the same role-filtered query the orchestrator runs.
"""
import sys
import logging
sys.path.insert(0, ".")
logging.basicConfig(level=logging.DEBUG)

from app.services.retrieval.vector_store import get_chroma_collection, query_vectors
from app.services.embeddings import get_embedding_provider, CohereEmbeddingProvider

DOC_ID = "e1a4bb71-bb68-42f8-afbd-5fd25983b011"
QUERY = "explain the python oop"

print("=== STEP 1: Embedding provider ===")
provider = get_embedding_provider()
print("Provider:", type(provider).__name__)

print()
print("=== STEP 2: Embed query ===")
if isinstance(provider, CohereEmbeddingProvider):
    vec = provider.embed([QUERY], input_type="search_query")[0]
else:
    vec = provider.embed([QUERY])[0]
print("Vector dim:", len(vec))
print("First 5 values:", vec[:5])

print()
print("=== STEP 3: Collection count ===")
col = get_chroma_collection()
print("Total in collection:", col.count())

print()
print("=== STEP 4: Query WITHOUT filter ===")
res_no_filter = query_vectors(query_embedding=vec, n_results=5)
ids = res_no_filter.get("ids", [[]])[0]
dists = res_no_filter.get("distances", [[]])[0]
metas = res_no_filter.get("metadatas", [[]])[0]
print("Returned", len(ids), "results")
for i, (cid, dist, meta) in enumerate(zip(ids, dists, metas)):
    relevance = max(0.0, 1.0 - dist / 2.0)
    print(f"  [{i+1}] score={relevance:.4f}  doc={meta.get('document_id','?')[:8]}  role={meta.get('access_role','?')}")

print()
print("=== STEP 5: Query WITH role+doc filter (admin user) ===")
where_filter = {
    "$and": [
        {"access_role": {"$in": ["customer", "staff", "manager", "admin"]}},
        {"document_id": {"$in": [DOC_ID]}},
    ]
}
res_filtered = query_vectors(query_embedding=vec, n_results=5, where=where_filter)
ids2 = res_filtered.get("ids", [[]])[0]
dists2 = res_filtered.get("distances", [[]])[0]
print("Returned", len(ids2), "results with filter")
for i, (cid, dist) in enumerate(zip(ids2, dists2)):
    relevance = max(0.0, 1.0 - dist / 2.0)
    print(f"  [{i+1}] score={relevance:.4f}  id={cid[:8]}")

print()
print("=== STEP 6: MIN_RELEVANCE_THRESHOLD check ===")
from app.services.generation.guardrails import MIN_RELEVANCE_THRESHOLD
print("MIN_RELEVANCE_THRESHOLD:", MIN_RELEVANCE_THRESHOLD)
if ids2:
    top_score = max(0.0, 1.0 - dists2[0] / 2.0)
    print("Top relevance score:", round(top_score, 4))
    print("Would PASS threshold:", top_score >= MIN_RELEVANCE_THRESHOLD)
else:
    print("NO RESULTS returned — this is the problem")
