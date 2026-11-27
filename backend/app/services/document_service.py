from pathlib import Path
import json
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.database.models import Document
from app.services.chunking_service import chunk_pages
from app.services.embedding_service import embed_texts
from app.services.pdf_service import extract_metadata, extract_pages
from app.services.vector_store_service import add_chunks, delete_document


def ingest_document(db: Session, original_filename: str, content: bytes) -> Document:
    document_id = str(uuid4())
    safe_name = Path(original_filename).name[:220] or "document.pdf"
    stored_name = f"{document_id}.pdf"
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = settings.upload_dir / stored_name
    document = Document(id=document_id, filename=safe_name, original_filename=safe_name,
                        file_path=str(path), file_size=len(content), status="processing")
    db.add(document)
    db.commit()
    try:
        path.write_bytes(content)
        document.metadata_json = json.dumps(extract_metadata(path))
        pages = extract_pages(path)
        chunks = chunk_pages(pages, document_id, safe_name)
        embeddings = embed_texts([str(c["text"]) for c in chunks])
        add_chunks(chunks, embeddings)
        document.status = "ready"
        db.commit()
        return document
    except Exception as exc:
        db.rollback()
        document = db.get(Document, document_id)
        if document:
            document.status = "failed"
            db.commit()
        try:
            delete_document(document_id)
        except Exception:
            pass
        path.unlink(missing_ok=True)
        if isinstance(exc, AppError):
            raise
        raise AppError("Document processing failed. Check that the embedding model is available.", 503) from exc


def remove_document(db: Session, document: Document) -> None:
    try:
        delete_document(document.id)
    except Exception as exc:
        raise AppError("Could not remove document vectors from the index.", 503) from exc
    Path(document.file_path).unlink(missing_ok=True)
    db.delete(document)
    db.commit()


def get_document(db: Session, document_id: str) -> Document:
    doc = db.get(Document, document_id)
    if not doc:
        raise AppError("Document was not found.", 404)
    return doc


def list_documents(db: Session) -> list[Document]:
    return list(db.scalars(select(Document).order_by(Document.created_at.desc())).all())
