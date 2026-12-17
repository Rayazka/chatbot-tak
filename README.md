# Chatbot TAK Telkom University

RAG chatbot for Transkrip Aktivitas Kemahasiswaan (TAK) and SKPI services.
It answers from `SK_TAK_2025.md` and `TemplateAI.csv`, streams answers with citations, keeps short chat memory, collects feedback, and has an admin dashboard for documents and anonymous analytics.

## Current status

- Backend, retrieval, chat memory, streaming API, admin API, web chat, admin dashboard, durable data, PDF/DOCX upload, restore, Docker Compose, and HTTPS proxy are implemented.
- Python tests: 59 passed. Frontend logic tests: 6 passed. Production frontend build: passed.
- Live Groq checks, live accuracy targets, 50-user load test, Docker Compose/HTTPS test, browser manual checks, and admin UAT are **not yet verified** in this workspace. See `.agents/REVIEW.md`.

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer and npm
- Docker with Compose only when you deploy with containers
- A Groq API key for real ingestion, real chat, and live evaluation

## Environment variables

| Name | Purpose |
| --- | --- |
| `GROQ_API_KEY` | Groq API key. Never commit it. |
| `ADMIN_PASSWORD_HASH` | SHA-256 hex of the admin password. |
| `AUTH_SECRET` | Long random secret used to sign admin tokens. |
| `ALLOWED_ORIGINS` | Comma-separated browser origins allowed to call the API. |
| `DATA_DIR` | Folder for `store.json`, sessions, feedback, and query logs. |
| `DOMAIN` | Public domain for Caddy HTTPS. Use `localhost` for a local check. |
| `BACKEND_URL` | Backend URL used by Next.js rewrites. Default `http://127.0.0.1:8000`. |

Copy `.env.example` to `.env` for Docker. Never commit `.env`.

Generate an admin password hash:

```bash
python -c "import hashlib,getpass; print(hashlib.sha256(getpass.getpass().encode()).hexdigest())"
```

Generate `AUTH_SECRET`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Local development

Backend:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
python -m pip install -r requirements.txt
export GROQ_API_KEY="your-key"
python -m ingestion.build_store
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

In a second terminal, set `ADMIN_PASSWORD_HASH` and `AUTH_SECRET` or use defaults for chat only. For persistent local data, set `DATA_DIR=./data`.

Frontend:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:3000` for chat and `http://127.0.0.1:3000/admin` for admin.

## Checks

```bash
python -m pytest -q
python -m eval.run_eval --mode offline
cd frontend && npm test && npm run build
```

Live evaluation needs `GROQ_API_KEY` and `data/store.json`:

```bash
python -m eval.run_eval --mode live
```

Load test against a running backend:

```bash
python -m eval.load_test --url http://127.0.0.1:8000/api/chat --concurrency 50 --requests 50
```

## Run with Docker Compose

```bash
cp .env.example .env
# Fill GROQ_API_KEY, ADMIN_PASSWORD_HASH, AUTH_SECRET, and DOMAIN.
docker compose up -d --build
docker compose ps
```

Open `https://DOMAIN` (or `https://localhost`). Caddy obtains a public certificate for a real domain. For `localhost`, Caddy uses a local certificate, so trust it or use `curl -k` for a local check.

## Documentation

- `docs/admin-guide.md` — admin login, upload, deactivate/activate, and analytics.
- `docs/operator-runbook.md` — start, backup, restore, secrets, rollback, evaluation, and load test.
- `docs/uat-checklist.md` — manual UAT checklist for admin staff.
- `.agents/1-PRD-UTUH.md` — approved baseline and task status.
- `.agents/REVIEW.md` — verification evidence and open blockers.

## Project structure

- `ingestion/` — chunking, extraction, and store builder.
- `retriever/` — cosine search and store persistence.
- `prompter/` — prompt guardrails and follow-up rewriting.
- `chat/` — answer flow and session memory.
- `backend/app/` — FastAPI app, auth, storage, security, and API routes.
- `frontend/` — Next.js chat widget and admin dashboard.
- `eval/` — dataset, evaluation, and load test.
- `tests/` — Python unit and API tests.
