from app.core.config import settings


def chunk_pages(pages: list[dict[str, int | str]], document_id: str, filename: str) -> list[dict[str, int | str]]:
    size, overlap = settings.chunk_size, settings.chunk_overlap
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("Chunk overlap must be non-negative and smaller than chunk size.")
    chunks: list[dict[str, int | str]] = []
    for page in pages:
        text = str(page["text"])
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start + size // 2, end)
                if boundary > start:
                    end = boundary
            content = text[start:end].strip()
            if content:
                chunks.append({"text": content, "document_id": document_id, "filename": filename,
                               "page_number": int(page["page_number"]), "chunk_index": len(chunks)})
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
