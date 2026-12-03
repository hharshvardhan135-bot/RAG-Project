# DocGPT Project Walkthrough

This guide explains the current source code, the upload-to-answer flow, and where each kind of data is stored. It is written to use as a project walkthrough or portfolio presentation reference.

## 1. What DocGPT does

DocGPT is a local-first PDF question-answering app. It can answer general questions with Ollama, and it can search uploaded PDFs for relevant passages, answer from those passages, and show the filename and page as sources.

The React client runs in the browser. FastAPI handles the API. SQLite stores document and chat records. ChromaDB stores searchable text chunks and their embeddings. Sentence Transformers creates embeddings locally, and Ollama runs the configured chat model locally.

## 2. System diagram

```mermaid
flowchart LR
    U[User in React UI] -->|PDF upload / chat question| V[Vite dev proxy]
    V -->|/api| F[FastAPI routes]
    F --> D[(SQLite: documents and chats)]
    F --> P[PDF extraction and chunking]
    P --> E[Sentence Transformers]
    E --> C[(Persistent ChromaDB index)]
    F -->|question embedding| E
    C -->|relevant passages + page metadata| F
    F -->|local streamed chat request| O[Ollama]
    O -->|tokens| F
    F -->|SSE tokens, sources, completion| U
```

During local development, Vite proxies `/api` to `http://127.0.0.1:8000`. This keeps browser requests same-origin even when Vite chooses a different local port.

## 3. Document upload and indexing flow

1. The user chooses or drops a PDF in `frontend/src/components/documents/DocumentUpload.jsx`.
2. `useDocuments` calls `documentService.uploadDocument`; Axios sends `POST /api/documents/upload` as multipart form data.
3. Vite forwards `/api` to FastAPI. The route in `backend/app/api/routes/documents.py` checks the size, `.pdf` extension, and PDF signature.
4. `backend/app/services/document_service.py` creates a UUID document ID and a SQL row with `processing` status. It saves the original PDF under that ID so user filenames cannot overwrite another file.
5. `backend/app/services/pdf_service.py` uses PyMuPDF to extract each page separately and read available PDF metadata. A PDF with no extractable text is rejected; scanned-image OCR is not currently included.
6. `backend/app/utils/text_cleaner.py` normalizes extraction whitespace. `backend/app/services/chunking_service.py` splits each page into configurable chunks, defaulting to 900 characters with 150 characters of overlap. Each chunk keeps its document ID, filename, original page number, and chunk index.
7. `backend/app/services/embedding_service.py` uses the configured Sentence Transformers model to create normalized vectors. The model instance is cached in the backend process rather than loaded for each chunk.
8. `backend/app/services/vector_store_service.py` stores chunk text, embeddings, and metadata in the persistent `document_chunks` Chroma collection.
9. Only after indexing succeeds does the SQL document row become `ready`. The upload endpoint currently waits for extraction and indexing before it returns success.
10. The document list refreshes in the UI. Selecting a document limits later retrieval to that document; with no selection, chat searches all ready documents.

## 4. Question and answer flow

1. `ChatInput.jsx` submits the question. `useChat.js` sends it with the current session ID and selected document IDs.
2. `POST /api/chat/` in `backend/app/api/routes/chat.py` returns Server-Sent Events (SSE), so text arrives token by token.
3. `backend/app/services/chat_service.py` loads the session history and ready documents. If documents are available, it searches them even when the wording does not explicitly say “PDF” or “report.”
4. `backend/app/services/retrieval_service.py` embeds the question with the same embedding model and queries ChromaDB. Results under the configured similarity threshold are discarded. Selected document IDs are applied as a metadata filter.
5. If relevant passages remain, DocGPT builds a compact context containing each filename and page and labels the response `document_grounded`. Those passages and source metadata are sent to Ollama with the grounded system prompt.
6. If no passage is relevant and the wording explicitly asks about a document, the grounded prompt is told that evidence is insufficient. If it looks like an unrelated general question, the separate general prompt is used without document context or citations.
7. `backend/app/services/llm_service.py` calls Ollama’s local `/api/chat` endpoint with streaming enabled. The backend relays `start`, `token`, `done`, or `error` events as SSE.
8. The UI appends token events immediately. At completion it displays the actual retrieved source cards under document-grounded answers.
9. The user’s message is saved before generation. A completed assistant response, response type, and source references are saved after generation. If the user stops generation, the partial assistant text is saved as well.

## 5. Where project data is stored

The current `.env` resolves to SQLite. These are the current paths for this workspace; environment variables can change them.

| Data | Current location | What it contains |
|---|---|---|
| Uploaded PDFs | `C:\Users\Harsh\OneDrive\Desktop\RAG PROJECT\backend\uploads\` | Original uploaded PDFs, saved as UUID-based filenames |
| SQL database | `C:\Users\Harsh\OneDrive\Desktop\RAG PROJECT\backend\document_assistant.db` | Document rows, chat sessions, user/assistant messages, response type, and serialized citations |
| Vector index | `C:\Users\Harsh\OneDrive\Desktop\RAG PROJECT\backend\chroma_db\` | Persistent Chroma database, embedded chunk text, vectors, and chunk metadata |
| App configuration | `backend/.env` | Database URL, paths, model names, chunk/retrieval settings, and API settings; do not share this file if it contains credentials |
| Theme preference | Browser local storage, key `docgpt-theme` | The user’s light/dark theme choice only |
| Model files | Ollama/Sentence Transformers managed cache outside this project | Downloaded model weights; documents and prompts are sent to the local model endpoint configured in `.env` |

### SQL tables

- `documents`: ID, display/original filename, file path, size, PDF metadata, processing status, and creation time.
- `chat_sessions`: ID, title, creation time, and last update time.
- `chat_messages`: session ID, role, message content, response type, serialized source references, and creation time.

### Chroma records

Each indexed chunk includes its text and an embedding plus metadata such as `document_id`, `filename`, `page_number`, and `chunk_index`. Chroma is separate from SQLite; the SQL database does not contain the embedding vectors.

Deleting a document removes its stored PDF, SQL document row, and Chroma vectors. Deleting a chat removes its session and associated messages. The current setup has no login or user table.

## 6. Source file map

```text
RAG PROJECT/
├── PROJECT_WALKTHROUGH.md       # This architecture and demo guide
├── README.md                    # Install, run, API, and configuration instructions
├── backend/
│   ├── .env.example             # Backend settings template
│   ├── requirements.txt         # Python dependencies
│   ├── uploads/                 # Local source PDFs (git-ignored)
│   ├── chroma_db/               # Local persistent vector index (git-ignored)
│   ├── document_assistant.db    # Local SQLite database (git-ignored)
│   ├── app/
│   │   ├── main.py              # FastAPI app, middleware, lifecycle, route registration
│   │   ├── api/routes/
│   │   │   ├── documents.py     # Upload, list, detail, delete document endpoints
│   │   │   ├── chat.py          # Streaming chat and session endpoints
│   │   │   └── health.py        # Backend health endpoint
│   │   ├── core/
│   │   │   ├── config.py        # Environment-based settings
│   │   │   ├── exceptions.py    # Consistent application errors
│   │   │   └── logging.py       # Logging setup
│   │   ├── database/
│   │   │   ├── database.py      # SQLAlchemy engine and DB session dependency
│   │   │   └── models.py        # Documents, chat sessions, and messages tables
│   │   ├── schemas/             # Pydantic request and response types
│   │   ├── services/
│   │   │   ├── document_service.py   # Ingestion and deletion orchestration
│   │   │   ├── pdf_service.py        # PDF page text and metadata extraction
│   │   │   ├── chunking_service.py   # Page-preserving chunk creation
│   │   │   ├── embedding_service.py  # Cached Sentence Transformers model
│   │   │   ├── vector_store_service.py # Persistent Chroma operations
│   │   │   ├── retrieval_service.py  # Query embedding and relevance filtering
│   │   │   ├── question_router.py    # Document intent and follow-up signals
│   │   │   ├── llm_service.py        # Local Ollama prompts and token stream
│   │   │   └── chat_service.py       # Retrieval, context, citations, persistence
│   │   └── utils/              # Text cleanup and upload validation
│   └── tests/                  # Unit and API-level QA tests
└── frontend/
    ├── .env.example            # API base URL template
    ├── package.json            # JavaScript dependencies and scripts
    ├── vite.config.js          # React plugin and local `/api` proxy
    └── src/
        ├── main.jsx, App.jsx   # React entry and app routes/state wiring
        ├── components/
        │   ├── layout/          # Sidebar and header
        │   ├── chat/            # Chat input, messages, streaming, citations
        │   ├── documents/       # PDF upload and document cards/lists
        │   └── common/          # Loading, error, and empty states
        ├── pages/               # Dashboard and chat screens
        ├── services/             # HTTP API, document, and chat calls
        ├── hooks/                # Document and chat state
        ├── context/              # Shared chat state provider
        └── index.css, theme.css  # Base styles and light/dark themes
```

## 7. How to demonstrate it

1. Start Ollama and make sure the configured model is installed (`ollama pull llama3.2` if needed).
2. Start the backend from `backend/` and the frontend from `frontend/` using the commands in `README.md`.
3. Upload a text-based annual report PDF and wait for the UI to report that it is indexed.
4. Ask: “According to the report, what was total revenue?” Show the streaming answer and page source.
5. Ask an unrelated question such as “What is an API?” Show that it answers generally without document citations.
6. Explain that chat history and metadata live in SQLite, PDFs live in `uploads/`, and chunk vectors live in `chroma_db/`.

For repeatable QA, run `cd backend; .\.venv\Scripts\python.exe -m pytest`. The API-level company-report test uses a generated PDF and deterministic test doubles, so it does not require Ollama or a network model download.

## 8. Current scope and limitations

This is a local, single-user project. Upload indexing is synchronous. The parser supports machine-readable PDF text but not OCR for scanned/image-only reports. Financial tables and unusual reading orders should be validated with representative documents. Do not expose it publicly for confidential multi-user use until authentication, per-user authorization, durable background jobs, migrations, managed storage, and backups are implemented.
