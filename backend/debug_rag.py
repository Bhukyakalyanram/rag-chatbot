import sys
import os
sys.path.insert(0, ".")

from app.core.database import SessionLocal
from app.models import Document, Chunk
from app.services.ingestion.extract import extract_text
from app.services.ingestion.chunking import chunk_text
from app.services.embeddings import get_embedding_provider
from app.services.retrieval.vector_store import get_chroma_collection, query_vectors
from app.services.retrieval.retriever import retrieve, _allowed_access_roles
from app.models.user import User
from app.services.generation.prompts import build_user_prompt
import json
import glob

db = SessionLocal()
try:
    document = db.query(Document).first()
    if not document:
        print("ERROR: No documents found in DB!")
        sys.exit(1)
        
    DOC_ID = str(document.id)
    # find file path matching the doc id
    files = glob.glob(f"d:/Downloads/kb-chatbot-phase0-8/kb-chatbot/backend/data/uploads/{DOC_ID}*")
    if not files:
        print(f"ERROR: Could not find upload file for {DOC_ID}")
        sys.exit(1)
    FILE_PATH = files[0]
    
    QUESTION = "Kalyan"

    class MockRole:
        name = "admin"

    class MockUser:
        id = "1"
        role = MockRole()

    user = MockUser()

    print("--- DEBUGGING RAG PIPELINE END-TO-END ---")
    print(f"Target Document ID: {DOC_ID}")
    print(f"Target File: {FILE_PATH}")
    print(f"Question: {QUESTION}\n")

    print("1. Verify PDF text extraction")
    with open(FILE_PATH, "rb") as f:
        file_bytes = f.read()
    text = extract_text(file_bytes, document.source_type)
    print(f"   -> Extracted text length: {len(text)}")
    print(f"   -> First 500 chars:\n{text[:500]}\n")
    if not text.strip():
        print("   -> ERROR: Extracted text is empty!")
        sys.exit(1)

    print("2. Verify chunking")
    pieces = chunk_text(text)
    print(f"   -> Number of chunks created: {len(pieces)}")
    if pieces:
        print(f"   -> Chunk 1:\n{pieces[0][:200]}...\n")
    if len(pieces) > 1:
        print(f"   -> Chunk 2:\n{pieces[1][:200]}...\n")
    if not pieces:
        print("   -> ERROR: No chunks created!")
        sys.exit(1)

    print("3. Verify embedding generation")
    provider = get_embedding_provider()
    print(f"   -> Using embedding provider: {type(provider).__name__}")
    # Embed the chunks
    vectors = provider.embed(pieces[:min(2, len(pieces))])
    print(f"   -> Generated {len(vectors)} embeddings (for first {len(vectors)} chunks).")
    if vectors:
        print(f"   -> Embedding dimensions: {len(vectors[0])}")
    else:
        print("   -> ERROR: Embeddings generation returned empty!")
        sys.exit(1)

    print("\n4. Verify vector database insertion")
    col = get_chroma_collection()
    print(f"   -> Total vector count in Chroma collection: {col.count()}")
    doc_results = col.get(where={"document_id": DOC_ID})
    num_vectors_in_db = len(doc_results["ids"])
    print(f"   -> Total vector count for THIS document: {num_vectors_in_db}")
    if num_vectors_in_db == 0:
        print("   -> ERROR: No vectors stored for this document in ChromaDB!")
        
    chunk_count_pg = db.query(Chunk).filter(Chunk.document_id == DOC_ID).count()
    print(f"   -> Insert queries in Postgres (Chunks table): {chunk_count_pg}")

    print("\n5. Verify retrieval (similarity search)")
    print(f"   -> Simulating retrieve() for question: '{QUESTION}'")
    chunks = retrieve(QUESTION, user, top_k=5, document_ids=[DOC_ID])
    print(f"   -> Retrieved {len(chunks)} documents")
    for i, c in enumerate(chunks, 1):
        print(f"      [Chunk {i}] score: {c.relevance_score}, doc_id: {c.document_id}, len: {len(c.content)}")
    
    print("\n6 & 7. Verify context creation and LLM prompt")
    context_block = build_user_prompt(QUESTION, chunks)
    print("   -> Final User Prompt (including context):")
    print("=" * 60)
    print(context_block)
    print("=" * 60)
    
    if not chunks:
        print("   -> ERROR: Context is empty because no chunks were retrieved!")
    
    print("\n8. Verify metadata filtering")
    allowed_roles = _allowed_access_roles(user)
    print(f"   -> Allowed roles for user 'admin': {allowed_roles}")
    sample_meta = doc_results["metadatas"][0] if doc_results["metadatas"] else "N/A"
    print(f"   -> Sample document metadata in ChromaDB: {sample_meta}")

finally:
    db.close()
