from fastapi import APIRouter, Depends, File, UploadFile
import json
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.database.database import get_db
from app.database.models import Document
from app.schemas.document_schema import DocumentOut, UploadOut
from app.services.document_service import get_document, ingest_document, list_documents, remove_document
from app.utils.validators import validate_pdf

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=UploadOut, status_code=201)
def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = file.file.read(settings.max_upload_bytes + 1)
    validate_pdf(file.filename or "", len(content), settings.max_upload_bytes)
    if not content.startswith(b"%PDF-"):
        raise AppError("The uploaded file is not a valid PDF.")
    doc = ingest_document(db, file.filename or "document.pdf", content)
    result = UploadOut.model_validate(doc).model_dump()
    result["metadata"] = json.loads(doc.metadata_json)
    result["message"] = "Document indexed and ready."
    return result


@router.get("/", response_model=list[DocumentOut])
def documents(db: Session = Depends(get_db)):
    return [{"id": doc.id, "filename": doc.filename, "original_filename": doc.original_filename,
             "file_size": doc.file_size, "status": doc.status, "created_at": doc.created_at,
             "metadata": json.loads(doc.metadata_json)} for doc in list_documents(db)]


@router.get("/{document_id}", response_model=DocumentOut)
def document_detail(document_id: str, db: Session = Depends(get_db)):
    doc = get_document(db, document_id)
    return {"id": doc.id, "filename": doc.filename, "original_filename": doc.original_filename,
            "file_size": doc.file_size, "status": doc.status, "created_at": doc.created_at,
            "metadata": json.loads(doc.metadata_json)}


@router.delete("/{document_id}", status_code=204)
def document_delete(document_id: str, db: Session = Depends(get_db)):
    remove_document(db, get_document(db, document_id))
