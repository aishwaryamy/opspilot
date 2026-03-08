# OpsPilot

OpsPilot is a full-stack AI agent SaaS demo built with:
- Next.js + TypeScript
- FastAPI + Python
- PostgreSQL + pgvector
- Redis
- OpenAI APIs

## Features
- Chat with tool calling
- Document ingestion
- Vector retrieval
- User memory
- Browser file upload
- Multi-panel UI
- Basic eval tests

## Local development

### Backend
cd apps/api
source .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

### Frontend
cd apps/web
npm run dev
