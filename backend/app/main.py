"""
Knowledge Base Chatbot (RAG) - FastAPI entrypoint.

This is the Phase 0 skeleton. Routers, DB session wiring, and middleware
are added in later phases (Phase 3: Auth & RBAC, Phase 4: Ingestion, etc.)
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


# Routers will be included here starting Phase 3:
# from app.api import auth, documents, chat, feedback, analytics
# app.include_router(auth.router)
