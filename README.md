# Knowledge Base Chatbot (RAG)

A retrieval-augmented chatbot that answers questions from company knowledge base
documents (PDFs, DOCX, web pages, FAQs, manuals) with grounded, cited responses,
admin document management, role-based access control, and conversation analytics.

## Status
✅ Phases 0–8 complete: scaffolding, SRS/architecture, data model, auth/RBAC,
ingestion pipeline, retrieval, generation + guardrails, feedback/governance,
and a working CRUD dashboard + chat UI. Remaining: analytics reporting,
DevOps/deployment automation, expanded test suite, and final packaging
(see `/docs`).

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

## Local Setup
Requires: Python 3.12+, PostgreSQL, Redis.

```bash
# 1. Database + Redis (adjust for your OS; example shown for Debian/Ubuntu)
sudo service postgresql start
sudo service redis-server start
sudo -u postgres psql -c "CREATE USER kb_admin WITH PASSWORD 'devpassword';"
sudo -u postgres psql -c "CREATE DATABASE kb_chatbot OWNER kb_admin;"

# 2. Backend setup
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # then edit DATABASE_URL / REDIS_URL / secrets as needed

# 3. Apply migrations and seed baseline roles + a default admin user
python -m alembic upgrade head
python -m app.core.seed
# -> creates roles (admin/manager/staff/customer) and admin@kb-chatbot.com / ChangeMe123!

# 4. Run the API (serves the dashboard/chat frontend too, at the same address)
uvicorn app.main:app --reload --port 8000
# Open http://localhost:8000/  ->  log in with admin@kb-chatbot.com / ChangeMe123!
# Swagger/OpenAPI docs at http://localhost:8000/docs

# 5. In a second terminal: start the Celery worker for async document ingestion
cd backend && source .venv/bin/activate
celery -A app.workers.celery_app worker --loglevel=info
```

### Running without OpenAI/Anthropic API keys
By default (`LLM_PROVIDER` unset or no API key present), the app falls back to
dependency-free offline providers for both embeddings and answer generation —
the full pipeline (upload → chunk → embed → retrieve → generate → cite) runs
and can be verified with no external API calls or cost. Set `OPENAI_API_KEY`
(and `LLM_PROVIDER=openai`) in `.env` for real semantic embeddings and LLM-
generated answers; no code changes needed.

## What you can verify right now
1. Log in as `admin@kb-chatbot.com` / `ChangeMe123!` (seeded by `app/core/seed.py`)
2. **Documents tab**: upload a `.md`/FAQ file with an access role — watch it move from `pending` → `ready` (Celery processes it asynchronously)
3. **Chat tab**: ask a question — get a cited, confidence-scored answer grounded in your uploaded docs
4. Register a `customer` user and a `staff` user (`POST /auth/register`) and compare what each can retrieve for the same question — access control is enforced at the retrieval layer, not just the UI
5. Give a message "incorrect"/"incomplete" feedback, then check the **Review Queue** tab as admin
6. **Users tab**: disable a user — confirm they can no longer log in
7. **Overview tab**: live counts across users, documents, conversations, and flagged answers

## Repository Structure

## License
TBD
