from app.core.config import settings
from app.services.embedding_service import embed_texts
from app.services.vector_store_service import query_chunks


def retrieve(question: str, document_ids: list[str] | None = None) -> list[dict]:
    result = query_chunks(embed_texts([question])[0], settings.retrieval_top_k, document_ids)
    docs = (result.get("documents") or [[]])[0]
    metas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    found = []
    for text, metadata, distance in zip(docs, metas, distances):
        similarity = 1.0 - float(distance)
        if similarity >= settings.retrieval_min_similarity:
            found.append({**metadata, "text": text, "similarity": similarity})
    return found
