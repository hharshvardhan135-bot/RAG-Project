# DocGPT — Document Intelligence Assistant

A local-first PDF assistant with a React/Vite interface, FastAPI API, SQLAlchemy persistence, ChromaDB retrieval, Sentence Transformers embeddings, and Ollama inference. It supports document-grounded answers with page citations and general conversation in the same chat.

## Architecture

- `frontend/src/components`: reusable layout, chat, and document UI.
- `frontend/src/hooks`: client state and API orchestration.
- `backend/app/api/routes`: HTTP validation and response handling.
- `backend/app/services`: document ingestion, vector retrieval, routing, and LLM orchestration.
- `backend/app/database`: SQLAlchemy models and session lifecycle.

Uploads are stored under `backend/uploads`; vectors persist under `backend/chroma_db`. Both are ignored by Git. The backend defaults to local SQLite so it starts without a MySQL server; set `DATABASE_URL` to a MySQL URL for the requested MySQL deployment.

Document routing uses explicit document intent and document-contextual follow-ups. When a document-specific request is routed to RAG, results below the configured similarity threshold are discarded. An empty evidence set is sent to the grounded model prompt with instructions to state the evidence is insufficient. General questions use a separate prompt and never receive citations.

## Requirements

- Python 3.11 or newer
- Node.js 18 or newer
- MySQL 8 (optional for local development; SQLite is the default)
- Ollama installed and running with the configured chat model pulled

Sentence Transformers downloads its embedding model the first time it runs. Keep Ollama and the embedding model on the same machine for local-only inference and indexing.

## Run locally

### Backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit DATABASE_URL if using MySQL; create the database before starting.
ollama pull llama3.2
uvicorn app.main:app --reload
```

The API is at `http://localhost:8000`; OpenAPI docs are at `/docs`.

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`.

## Configuration

See `backend/.env.example` for database, upload limit, chunking, embedding model, Ollama model, retrieval threshold, and CORS settings. See `frontend/.env.example` for the API URL. Chunk overlap must be lower than chunk size.

## API

- `POST /api/documents/upload` — multipart PDF upload and synchronous indexing
- `GET /api/documents/` and `GET /api/documents/{document_id}`
- `DELETE /api/documents/{document_id}` — removes the file, SQL record, and vectors
- `POST /api/chat/` — streamed Server-Sent Events (`token`, `done`, or `error`), with question, optional session id, and optional selected document ids
- `POST /api/chat/sessions`, `GET /api/chat/sessions`
- `GET /api/chat/sessions/{session_id}/messages`, `DELETE /api/chat/sessions/{session_id}`
- `GET /api/health`

Document upload returns only after extraction, embedding, and indexing have completed. The UI displays progress for file transfer and a processing state while indexing runs.

## Tests

```powershell
cd backend
pytest
```

The unit tests cover text normalization, chunk metadata/page preservation, routing, citation-free general responses, and upload validation. Full integration tests that call Ollama or download models require those local services to be available.

## Current scope

This is a single-user, local development application with no authentication. PDF ingestion runs synchronously in the API worker, which is suitable for the initial portfolio build; a job queue and processing-status endpoint are the next step for large or concurrent workloads. A request that looks general is sent to general knowledge unless its intent clearly references a document or follows a document-grounded exchange. This keeps ordinary questions natural while reducing unsupported document claims.
