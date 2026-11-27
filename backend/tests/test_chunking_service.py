from app.services.chunking_service import chunk_pages


def test_chunks_preserve_page_and_document_metadata(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "chunk_size", 12)
    monkeypatch.setattr(settings, "chunk_overlap", 3)
    chunks = chunk_pages([{"page_number": 4, "text": "Alpha beta gamma delta"}], "doc-1", "notes.pdf")
    assert len(chunks) > 1
    assert all(c["document_id"] == "doc-1" and c["filename"] == "notes.pdf" for c in chunks)
    assert all(c["page_number"] == 4 for c in chunks)
    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks)))
