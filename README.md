# Knowledge Base Chatbot (RAG)

A retrieval-augmented chatbot that answers questions from company knowledge base
documents (PDFs, DOCX, web pages, FAQs, manuals) with grounded, cited responses,
admin document management, role-based access control, and conversation analytics.

## Status
🚧 Project scaffolding — see [`/docs/roadmap`](./docs) for the phased implementation plan.

## Tech Stack
| Layer | Technology |
|---|---|
| Backend | FastAPI, Swagger/OpenAPI |
| Frontend | HTML/CSS/JavaScript |
| Database | PostgreSQL |
| Auth | JWT + RBAC (admin, staff, manager, customer/user) |
| AI / RAG | LangChain / LangGraph, ChromaDB (or Pinecone), OpenAI/Anthropic |
| Background jobs | Celery + Redis |
| DevOps | Docker, docker-compose, GitHub Actions, AWS (EC2/ECS + RDS + S3) |

## Repository Structure
```
kb-chatbot/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routers
│   │   ├── core/           # config, security, DB session
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/
│   │   │   ├── ingestion/  # upload, extraction, chunking, embedding
│   │   │   ├── retrieval/  # vector search, filters, access control
│   │   │   └── generation/ # LLM answer generation, citations, guardrails
│   │   ├── workers/        # Celery tasks
│   │   └── main.py
│   ├── alembic/             # DB migrations
│   └── requirements.txt
├── frontend/
│   ├── public/
│   └── src/
│       ├── pages/
│       ├── components/
│       └── styles/
├── infra/
│   └── docker/              # Dockerfiles, docker-compose
├── docs/
│   ├── srs/                 # Software Requirements Specification
│   └── diagrams/            # Architecture & ER diagrams
├── tests/
│   ├── backend/
│   └── ai/                  # retrieval/generation evaluation tests
├── .env.example
└── .gitignore
```

## Local Setup (placeholder — finalized in Phase 10)
```bash
cp .env.example .env          # fill in secrets and API keys
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `GET http://localhost:8000/health`

## Roadmap
This project is being built in 12 phases (setup → SRS/architecture → data model →
auth → ingestion → retrieval → generation → feedback/governance → dashboard →
analytics → DevOps/deployment → testing → final packaging). See `/docs` for
design documents as they're produced.

## License
TBD
