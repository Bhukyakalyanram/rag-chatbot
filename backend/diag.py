import sys
import os
sys.path.insert(0, ".")

from app.core.config import settings
from app.services.retrieval.vector_store import get_chroma_collection
from app.core.database import SessionLocal
from app.models import Document, Chunk

DOC_ID = "e1a4bb71-bb68-42f8-afbd-5fd25983b011"

# 1. Embedding config
print("=== EMBEDDING CONFIG ===")
print("EMBEDDING_PROVIDER :", settings.EMBEDDING_PROVIDER)
print("COHERE_API_KEY set :", bool(settings.COHERE_API_KEY))
print()

# 2. ChromaDB state
print("=== CHROMADB STATE ===")
col = get_chroma_collection()
total = col.count()
print("Total vectors in ChromaDB :", total)

if total > 0:
    doc_results = col.get(where={"document_id": DOC_ID})
    vec_count = len(doc_results["ids"])
    print("Vectors for document      :", vec_count)
    if vec_count > 0:
        print("Sample metadata           :", doc_results["metadatas"][0])
else:
    print("ChromaDB is EMPTY — no documents ingested yet")
print()

# 3. PostgreSQL state
print("=== POSTGRESQL STATE ===")
db = SessionLocal()
try:
    doc = db.query(Document).filter(Document.id == DOC_ID).first()
    if doc:
        print("Document title  :", doc.title)
        print("Status          :", doc.status)
        print("access_role     :", doc.access_role)
        chunk_count = db.query(Chunk).filter(Chunk.document_id == DOC_ID).count()
        print("Chunks in DB    :", chunk_count)
    else:
        print("Document", DOC_ID, "NOT FOUND in PostgreSQL")

    # Also list all documents
    print()
    print("=== ALL DOCUMENTS ===")
    all_docs = db.query(Document).all()
    if not all_docs:
        print("No documents found in PostgreSQL at all.")
    for d in all_docs:
        chunks = db.query(Chunk).filter(Chunk.document_id == d.id).count()
        print(f"  [{d.status}] {d.title} | id={d.id} | chunks={chunks} | role={d.access_role}")
finally:
    db.close()
