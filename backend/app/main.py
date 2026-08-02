"""
Knowledge Base Chatbot (RAG) - FastAPI entrypoint.

This is the Phase 0 skeleton. Routers, DB session wiring, and middleware
are added in later phases (Phase 3: Auth & RBAC, Phase 4: Ingestion, etc.)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, documents, retrieval, chat

app = FastAPI(
    title="Knowledge Base Chatbot (RAG)",
    description="Retrieval-augmented chatbot for company knowledge bases.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in Phase 3 / before deployment
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["system"])
def health_check():
    """Simple liveness check used by Docker/AWS health probes."""
    return {"status": "ok", "service": "kb-chatbot-api"}


app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(retrieval.router)
app.include_router(chat.router)
# Further routers included as each phase adds them:
# app.include_router(feedback.router)    # Phase 7
# app.include_router(admin.router)       # Phase 8
# app.include_router(feedback.router)    # Phase 7
# app.include_router(admin.router)       # Phase 8
