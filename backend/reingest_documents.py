import sys
import logging
sys.path.insert(0, ".")
logging.basicConfig(level=logging.INFO)

from app.core.database import SessionLocal
from app.models import Document
from app.models.document import DocumentStatus

def main():
    db = SessionLocal()
    try:
        documents = db.query(Document).filter(Document.status == DocumentStatus.ready).all()
        if not documents:
            logging.info("No documents found with status 'ready'. Check if they are already 'pending' or 'failed'.")
            return
            
        logging.info(f"Found {len(documents)} documents to reingest.")
        for doc in documents:
            doc.status = DocumentStatus.pending
            logging.info(f"Resetting document: {doc.title} ({doc.id}) -> pending")
            
        db.commit()
        logging.info("Successfully marked all documents as pending. If the Celery worker is running, they will be processed shortly.")
    except Exception as e:
        db.rollback()
        logging.error(f"Error updating documents: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
