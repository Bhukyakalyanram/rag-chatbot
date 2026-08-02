"""
Knowledge Base Chatbot (RAG) - FastAPI entrypoint.

Wires together every phase's routers and serves the static HTML/CSS/JS
dashboard + chat UI (Phase 8) directly from the API process for easy
local running: `uvicorn app.main:app --reload` and open http://localhost:8000/
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import auth, documents, retrieval, chat, feedback, users, admin

app = FastAPI(
    title="Knowledge Base Chatbot (RAG)",
    description="Retrieval-augmented chatbot for company knowledge bases.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten before production deployment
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
app.include_router(feedback.router)
app.include_router(users.router)
app.include_router(admin.router)

# Serve the Phase 8 dashboard/chat frontend as static files.
# backend/app/main.py -> ../../frontend/public
FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "public"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
