# DocGPT — Document Intelligence Assistant

For a presentable architecture walkthrough, data-storage map, upload/chat diagrams, and source file guide, see [PROJECT_WALKTHROUGH.md](PROJECT_WALKTHROUGH.md).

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
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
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

The Vite development server proxies `/api` requests to `http://127.0.0.1:8000`, so local browser requests stay same-origin and do not depend on the selected Vite port matching CORS configuration. For a separate production frontend/API origin, set `VITE_API_URL` to the API base URL and set backend `CORS_ORIGINS` to the exact frontend origin.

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

The tests cover text normalization, chunk metadata/page preservation, routing, citation-free general responses, upload validation, and an API-level synthetic company-report flow from PDF extraction through cited answers. The API-level flow replaces embeddings and Ollama with deterministic test doubles; validating answer quality with your configured local models still requires Ollama and the embedding model to be running.

## Current scope

This is a single-user, local development application with no authentication. PDF ingestion runs synchronously in the API worker, which is suitable for the initial portfolio build; a job queue and processing-status endpoint are the next step for large or concurrent workloads. When documents are available, the assistant checks retrieval relevance even for ordinary questions: relevant passages produce a grounded answer, while unrelated questions continue through the general-knowledge path. Explicit document questions with no relevant evidence receive an insufficient-evidence answer.

Do not expose this version directly to the public internet or use it for confidential multi-user workloads yet. Before that, add authentication and per-user document authorization, managed file storage and backups, database migrations, and a durable background indexing queue. The current parser extracts machine-readable PDF text; image-only scanned PDFs need OCR, and complex table layouts should be validated against representative reports.
