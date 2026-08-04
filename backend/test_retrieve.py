import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.retrieval.retriever import retrieve
import logging

logging.basicConfig(level=logging.INFO)

class MockRole:
    name = "admin"

class MockUser:
    id = "test-user-id"
    role = MockRole()

def main():
    user = MockUser()
    
    query = "explain about the python oop"
    doc_id = "e9f41902-185a-49a8-8167-70a9e93d5058"
    
    print("Testing retrieval with document scope...")
    try:
        chunks = retrieve(query, user, top_k=5, document_ids=[doc_id])
        print(f"Returned {len(chunks)} chunks")
        for c in chunks:
            print(c)
    except Exception as e:
        print("Error during retrieval:", e)
        
    print("Testing retrieval WITHOUT document scope...")
    try:
        chunks = retrieve(query, user, top_k=5)
        print(f"Returned {len(chunks)} chunks")
        for c in chunks:
            print(f"ID: {c.chunk_id}, Score: {c.relevance_score}, DocID: {c.document_id}")
    except Exception as e:
        print("Error during retrieval:", e)

if __name__ == "__main__":
    main()
