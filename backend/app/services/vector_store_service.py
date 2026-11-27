from functools import lru_cache

import chromadb

from app.core.config import settings


@lru_cache(maxsize=1)
def collection():
    client = chromadb.PersistentClient(path=str(settings.chroma_dir))
    return client.get_or_create_collection("document_chunks", metadata={"hnsw:space": "cosine"})


def add_chunks(chunks: list[dict[str, int | str]], embeddings: list[list[float]]) -> None:
    if chunks:
        collection().upsert(ids=[f"{c['document_id']}:{c['chunk_index']}" for c in chunks],
                            documents=[str(c["text"]) for c in chunks], embeddings=embeddings,
                            metadatas=[{k: v for k, v in c.items() if k != "text"} for c in chunks])


def query_chunks(query_embedding: list[float], top_k: int, document_ids: list[str] | None = None):
    where = {"document_id": {"$in": document_ids}} if document_ids else None
    return collection().query(query_embeddings=[query_embedding], n_results=top_k, where=where,
                              include=["documents", "metadatas", "distances"])


def delete_document(document_id: str) -> None:
    collection().delete(where={"document_id": document_id})
