"""
Full system health check — read-only, no code changes.
Checks: Redis, Ollama, ChromaDB, PostgreSQL, RAG pipeline.
"""
import sys, json, urllib.request, socket
sys.path.insert(0, ".")

PASS = "PASS"
FAIL = "FAIL"
WARN = "WARN"

results = []

def check(name, status, detail=""):
    icon = "[OK]  " if status == PASS else ("[WARN]" if status == WARN else "[FAIL]")
    results.append((icon, name, detail))
    print(f"{icon}  {name:<35} {detail}")

# ── 1. Backend HTTP ──────────────────────────────────────────────────────────
try:
    with urllib.request.urlopen("http://localhost:8000/health", timeout=5) as r:
        data = json.loads(r.read())
        if data.get("status") == "ok":
            check("Backend API", PASS, "http://localhost:8000 → OK")
        else:
            check("Backend API", FAIL, str(data))
except Exception as e:
    check("Backend API", FAIL, str(e))

# ── 2. Redis ─────────────────────────────────────────────────────────────────
try:
    import redis as redis_lib
    r = redis_lib.Redis(host="localhost", port=6379, socket_timeout=3)
    r.ping()
    check("Redis", PASS, "localhost:6379 → PONG")
except Exception as e:
    check("Redis", FAIL, str(e))

# ── 3. Ollama ────────────────────────────────────────────────────────────────
try:
    with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5) as r:
        data = json.loads(r.read())
        models = [m["name"] for m in data.get("models", [])]
        has_llama = any("llama3.2" in m for m in models)
        if has_llama:
            check("Ollama (llama3.2)", PASS, f"Models: {', '.join(models)}")
        else:
            check("Ollama (llama3.2)", WARN, f"Running but llama3.2 not found. Models: {models}")
except Exception as e:
    check("Ollama", FAIL, str(e))

# ── 4. ChromaDB ──────────────────────────────────────────────────────────────
try:
    from app.services.retrieval.vector_store import get_chroma_collection
    col = get_chroma_collection()
    count = col.count()
    if count > 0:
        check("ChromaDB", PASS, f"{count} vectors stored")
    else:
        check("ChromaDB", WARN, "Collection is EMPTY — no documents ingested")
except Exception as e:
    check("ChromaDB", FAIL, str(e))

# ── 5. PostgreSQL / Documents ─────────────────────────────────────────────────
try:
    from app.core.database import SessionLocal
    from app.models import Document
    from app.models.document import DocumentStatus
    db = SessionLocal()
    total = db.query(Document).count()
    ready = db.query(Document).filter(Document.status == DocumentStatus.ready).count()
    failed = db.query(Document).filter(Document.status == DocumentStatus.failed).count()
    pending = db.query(Document).filter(Document.status == DocumentStatus.pending).count()
    db.close()
    detail = f"{total} docs total | {ready} ready | {pending} pending | {failed} failed"
    if ready > 0:
        check("PostgreSQL / Documents", PASS, detail)
    elif failed > 0:
        check("PostgreSQL / Documents", WARN, detail + " ← some failed")
    else:
        check("PostgreSQL / Documents", WARN, "No ready documents found")
except Exception as e:
    check("PostgreSQL / Documents", FAIL, str(e))

# ── 6. Embedding Provider ─────────────────────────────────────────────────────
try:
    from app.services.embeddings import get_embedding_provider, CohereEmbeddingProvider
    from app.core.config import settings
    provider = get_embedding_provider()
    pname = type(provider).__name__
    if isinstance(provider, CohereEmbeddingProvider):
        check("Embedding Provider", PASS, f"CohereEmbeddingProvider (embed-english-v3.0, 1024-dim)")
    else:
        check("Embedding Provider", WARN, f"{pname} — not Cohere (COHERE_API_KEY may be missing)")
except Exception as e:
    check("Embedding Provider", FAIL, str(e))

# ── 7. RAG Retrieval ─────────────────────────────────────────────────────────
try:
    from app.services.retrieval.vector_store import query_vectors
    from app.services.embeddings import get_embedding_provider, CohereEmbeddingProvider
    provider = get_embedding_provider()
    q = "what is python"
    if isinstance(provider, CohereEmbeddingProvider):
        vec = provider.embed([q], input_type="search_query")[0]
    else:
        vec = provider.embed([q])[0]
    res = query_vectors(query_embedding=vec, n_results=3)
    ids = res.get("ids", [[]])[0]
    dists = res.get("distances", [[]])[0]
    if ids:
        top_score = round(max(0.0, 1.0 - dists[0] / 2.0), 4)
        check("RAG Retrieval", PASS, f"Returned {len(ids)} chunks, top score={top_score}")
    else:
        check("RAG Retrieval", WARN, "Returned 0 chunks — ChromaDB may be empty")
except Exception as e:
    check("RAG Retrieval", FAIL, str(e))

# ── 8. Ollama Generation ──────────────────────────────────────────────────────
try:
    payload = {
        "model": "llama3.2",
        "messages": [{"role": "user", "content": "Reply with exactly: RAG OK"}],
        "options": {"temperature": 0, "num_predict": 10},
        "stream": False,
    }
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        out = json.loads(resp.read().decode())
        reply = out["message"]["content"].strip()
        check("Ollama Generation", PASS, f"llama3.2 replied: {reply!r}")
except Exception as e:
    check("Ollama Generation", FAIL, str(e))

# ── 9. Frontend ───────────────────────────────────────────────────────────────
try:
    with urllib.request.urlopen("http://localhost:5173", timeout=5) as r:
        check("Frontend (Vite)", PASS, "http://localhost:5173 → reachable")
except Exception as e:
    check("Frontend (Vite)", WARN, f"Not reachable via HTTP ({e}) — may still be loading")

# ── Summary ───────────────────────────────────────────────────────────────────
print()
print("=" * 65)
passed  = sum(1 for r in results if r[0] == "✅")
warned  = sum(1 for r in results if r[0] == "⚠️")
failed  = sum(1 for r in results if r[0] == "❌")
print(f"SUMMARY: {passed} passed | {warned} warnings | {failed} failed")
print("=" * 65)
