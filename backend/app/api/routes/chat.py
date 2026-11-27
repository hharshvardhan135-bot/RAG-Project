import json
import logging
from uuid import uuid4

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.database.database import get_db
from app.database.models import ChatMessage, ChatSession
from app.schemas.chat_schema import ChatRequest, MessageOut, SessionCreate, SessionOut
from app.services.chat_service import stream_question

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("/")
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    async def events():
        try:
            async for event in stream_question(db, request.question, request.session_id, request.document_ids):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except AppError as exc:
            yield f"data: {json.dumps({'type': 'error', 'detail': exc.detail}, ensure_ascii=False)}\n\n"
        except Exception:
            logger.exception("Chat stream failed")
            yield f"data: {json.dumps({'type': 'error', 'detail': 'The response could not be generated.'})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache", "X-Accel-Buffering": "no",
    })


@router.post("/sessions", response_model=SessionOut, status_code=201)
def create_session(request: SessionCreate, db: Session = Depends(get_db)):
    session = ChatSession(id=str(uuid4()), title=request.title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/sessions", response_model=list[SessionOut])
def sessions(db: Session = Depends(get_db)):
    return list(db.scalars(select(ChatSession).order_by(ChatSession.updated_at.desc())).all())


@router.get("/sessions/{session_id}/messages", response_model=list[MessageOut])
def messages(session_id: str, db: Session = Depends(get_db)):
    if not db.get(ChatSession, session_id):
        raise AppError("Chat session was not found.", 404)
    rows = db.scalars(select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.created_at)).all()
    return [{"id": m.id, "session_id": m.session_id, "role": m.role, "content": m.content,
             "response_type": m.response_type, "sources": json.loads(m.sources_json), "created_at": m.created_at} for m in rows]


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: str, db: Session = Depends(get_db)):
    session = db.get(ChatSession, session_id)
    if not session:
        raise AppError("Chat session was not found.", 404)
    db.delete(session)
    db.commit()
