import json
import asyncio
import logging
from collections.abc import AsyncIterator
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.core.exceptions import AppError
from app.database.models import ChatMessage, ChatSession, Document, utc_now
from app.services.llm_service import generate_answer, stream_answer
from app.services.question_router import should_use_documents
from app.services.retrieval_service import retrieve

logger = logging.getLogger(__name__)


async def _prepare_question(db: Session, question: str, session_id: str | None,
                            document_ids: list[str]) -> tuple[ChatSession, list[dict], str | None, list[dict], str]:
    if not question.strip():
        raise AppError("Question cannot be empty.")
    session = db.get(ChatSession, session_id) if session_id else None
    if session_id and not session:
        raise AppError("Chat session was not found.", 404)
    if not session:
        session = ChatSession(id=str(uuid4()), title=question.strip()[:70] or "New chat")
        db.add(session)
        db.flush()
    history_rows = db.scalars(select(ChatMessage).where(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at)).all()
    history = [{"role": m.role, "content": m.content, "response_type": m.response_type} for m in history_rows]
    ready_docs = db.scalars(select(Document).where(Document.status == "ready")).all()
    ready_ids = {doc.id for doc in ready_docs}
    missing_ids = set(document_ids) - ready_ids
    if missing_ids:
        raise AppError("One or more selected documents are unavailable or have not finished processing.", 404)
    selected = [doc_id for doc_id in document_ids if doc_id in ready_ids]
    explicit_document_intent = should_use_documents(question, bool(ready_docs), history)
    sources = []
    response_type = "general"
    context = None
    if ready_docs:
        search_ids = selected or list(ready_ids)
        try:
            chunks = await run_in_threadpool(retrieve, question, search_ids)
        except Exception as exc:
            if explicit_document_intent:
                raise AppError("Document search is currently unavailable. Check the embedding model and vector index.", 503) from exc
            logger.exception("Optional document search failed; continuing with a general answer")
            chunks = []
        if chunks:
            context = "\n\n".join(f"[{c['filename']} — page {c['page_number']}]\n{c['text']}" for c in chunks)
            sources = [{"document_id": c["document_id"], "filename": c["filename"],
                        "page_number": int(c["page_number"]), "chunk_index": int(c["chunk_index"]),
                        "relevant_text": c["text"][:1000]} for c in chunks]
            response_type = "document_grounded"
        elif explicit_document_intent:
            context = "No retrieved document passages were sufficiently relevant. The uploaded documents do not provide enough information to answer the document-specific question. Do not use general knowledge to fill the gap."
            response_type = "document_grounded"
    return session, history, context, sources, response_type


async def answer_question(db: Session, question: str, session_id: str | None, document_ids: list[str]) -> dict:
    session, history, context, sources, response_type = await _prepare_question(db, question, session_id, document_ids)
    try:
        answer = await generate_answer(question, context, history)
    except RuntimeError as exc:
        raise AppError(str(exc), 503) from exc
    db.add(ChatMessage(id=str(uuid4()), session_id=session.id, role="user", content=question.strip()))
    db.add(ChatMessage(id=str(uuid4()), session_id=session.id, role="assistant", content=answer,
                       response_type=response_type, sources_json=json.dumps(sources)))
    session.updated_at = utc_now()
    db.commit()
    return {"session_id": session.id, "answer": answer, "response_type": response_type, "sources": sources}


async def stream_question(db: Session, question: str, session_id: str | None,
                          document_ids: list[str]) -> AsyncIterator[dict]:
    """Stream token events and persist the final answer when generation completes."""
    session, history, context, sources, response_type = await _prepare_question(db, question, session_id, document_ids)
    session_id = session.id
    db.add(ChatMessage(id=str(uuid4()), session_id=session_id, role="user", content=question.strip()))
    db.commit()
    yield {"type": "start", "session_id": session_id, "response_type": response_type, "sources": sources}

    answer_parts: list[str] = []
    try:
        async for token in stream_answer(question, context, history):
            answer_parts.append(token)
            yield {"type": "token", "content": token}
    except (asyncio.CancelledError, GeneratorExit):
        partial_answer = "".join(answer_parts).strip()
        if partial_answer:
            db.add(ChatMessage(id=str(uuid4()), session_id=session_id, role="assistant", content=partial_answer,
                               response_type=response_type, sources_json=json.dumps(sources)))
        session.updated_at = utc_now()
        db.commit()
        raise
    except RuntimeError as exc:
        yield {"type": "error", "detail": str(exc)}
        return

    answer = "".join(answer_parts).strip()
    if not answer:
        yield {"type": "error", "detail": "The model returned an empty answer."}
        return
    db.add(ChatMessage(id=str(uuid4()), session_id=session_id, role="assistant", content=answer,
                       response_type=response_type, sources_json=json.dumps(sources)))
    session.updated_at = utc_now()
    db.commit()
    yield {"type": "done", "session_id": session_id, "response_type": response_type, "sources": sources}
