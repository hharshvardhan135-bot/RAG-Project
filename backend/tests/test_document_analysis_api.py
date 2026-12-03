import json

import pymupdf as fitz
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.database import Base, get_db
from app.main import app
from app.services import chat_service, document_service


def test_pdf_upload_then_financial_question_uses_extracted_context(monkeypatch, tmp_path):
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    test_sessions = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    monkeypatch.setattr("app.main.engine", test_engine)
    monkeypatch.setattr("app.core.config.settings.upload_dir", tmp_path / "uploads")
    monkeypatch.setattr(document_service, "embed_texts", lambda texts: [[0.1, 0.2] for _ in texts])
    indexed_chunks = []
    monkeypatch.setattr(document_service, "add_chunks", lambda chunks, vectors: indexed_chunks.extend(chunks))
    def fake_retrieve(question, ids):
        if question == "What is a database?":
            return []
        return [{**indexed_chunks[0], "similarity": 0.82}]

    monkeypatch.setattr(chat_service, "retrieve", fake_retrieve)
    captured_contexts = []

    async def fake_stream_answer(question, context, history):
        captured_contexts.append(context)
        yield "The company's total revenue was $125 million."

    monkeypatch.setattr(chat_service, "stream_answer", fake_stream_answer)

    def override_get_db():
        db = test_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_text((72, 72), "Acme Corp 2025 annual report. Total revenue was $125 million. Net profit was $18 million.")
    pdf_bytes = pdf.tobytes()
    pdf.close()

    try:
        with TestClient(app) as client:
            assert client.get("/api/health").json() == {"status": "ok"}
            invalid = client.post("/api/documents/upload", files={
                "file": ("not-a-pdf.pdf", b"this is not a PDF", "application/pdf")
            })
            assert invalid.status_code == 400

            upload = client.post("/api/documents/upload", files={
                "file": ("acme_annual_report.pdf", pdf_bytes, "application/pdf")
            })
            assert upload.status_code == 201, upload.text
            document = upload.json()
            assert document["status"] == "ready"
            listed = client.get("/api/documents/")
            assert listed.status_code == 200
            assert listed.json()[0]["metadata"]["format"] == "PDF 1.7"
            detail = client.get(f"/api/documents/{document['id']}")
            assert detail.status_code == 200
            assert indexed_chunks[0]["page_number"] == 1
            assert "revenue was $125 million" in indexed_chunks[0]["text"]

            response = client.post("/api/chat/", json={
                "question": "What was total revenue?",
                "document_ids": [document["id"]],
            })
            assert response.status_code == 200
            events = [json.loads(line.removeprefix("data: ")) for line in response.text.splitlines()
                      if line.startswith("data: ")]
            assert events[0]["type"] == "start"
            assert events[0]["response_type"] == "document_grounded"
            assert events[-1]["type"] == "done"
            assert events[-1]["sources"][0]["filename"] == "acme_annual_report.pdf"
            assert "Total revenue was $125 million" in captured_contexts[0]

            general = client.post("/api/chat/", json={
                "session_id": events[-1]["session_id"],
                "question": "What is a database?",
                "document_ids": [document["id"]],
            })
            general_events = [json.loads(line.removeprefix("data: ")) for line in general.text.splitlines()
                              if line.startswith("data: ")]
            assert general_events[0]["response_type"] == "general"
            assert general_events[-1]["sources"] == []
            assert captured_contexts[1] is None

            history = client.get(f"/api/chat/sessions/{events[-1]['session_id']}/messages")
            assert history.status_code == 200
            assert [message["role"] for message in history.json()] == ["user", "assistant", "user", "assistant"]
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()
