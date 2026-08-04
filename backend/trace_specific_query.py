import sys
import logging
sys.path.insert(0, ".")
logging.basicConfig(level=logging.DEBUG)

from app.services.retrieval.vector_store import get_chroma_collection, query_vectors
from app.services.embeddings import get_embedding_provider, CohereEmbeddingProvider

DOC_ID = "50d7787e-fe87-4fc0-9afe-305c4a5cccb2"
QUERY = "kaalyan mail"

print("=== STEP 1: Embedding provider ===")
provider = get_embedding_provider()
print("Provider:", type(provider).__name__)

print()
print("=== STEP 2: Embed query ===")
if isinstance(provider, CohereEmbeddingProvider):
    vec = provider.embed([QUERY], input_type="search_query")[0]
else:
    vec = provider.embed([QUERY])[0]

print()
print("=== STEP 3: Collection count ===")
col = get_chroma_collection()
print("Total in collection:", col.count())
doc_results = col.get(where={"document_id": DOC_ID})
print(f"Vectors for this document : {len(doc_results['ids'])}")


print()
print("=== STEP 4: Query WITH doc filter ===")
where_filter = {
    "$and": [
        {"access_role": {"$in": ["customer", "staff", "manager", "admin"]}},
        {"document_id": {"$in": [DOC_ID]}},
    ]
}
res_filtered = query_vectors(query_embedding=vec, n_results=5, where=where_filter)
ids = res_filtered.get("ids", [[]])[0]
dists = res_filtered.get("distances", [[]])[0]
metas = res_filtered.get("metadatas", [[]])[0]

print("Returned", len(ids), "results with filter")
for i, (cid, dist, meta) in enumerate(zip(ids, dists, metas)):
    relevance = max(0.0, 1.0 - dist / 2.0)
    print(f"  [{i+1}] score={relevance:.4f}  id={cid[:8]} content={meta.get('content', '')[:50]!r}")

print()
print("=== STEP 5: MIN_RELEVANCE_THRESHOLD check ===")
from app.services.generation.guardrails import MIN_RELEVANCE_THRESHOLD
print("MIN_RELEVANCE_THRESHOLD:", MIN_RELEVANCE_THRESHOLD)
if ids:
    top_score = max(0.0, 1.0 - dists[0] / 2.0)
    print("Top relevance score:", round(top_score, 4))
    print("Would PASS threshold:", top_score >= MIN_RELEVANCE_THRESHOLD)
else:
    print("NO RESULTS returned — this is the problem")
