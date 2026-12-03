import re

DOCUMENT_INTENT = re.compile(r"\b(document|pdf|uploaded|according to|in the file|this file|this document|report|annual report|company report|in the report|from the report|chapter|page|summari[sz]e (it|this)|from (it|the document))\b", re.I)
FOLLOW_UP = re.compile(r"^(explain (this|that|it)|tell me more|why\??|how so\??|what about|and (what|how)|its |their )", re.I)


def should_use_documents(question: str, has_documents: bool, history: list[dict]) -> bool:
    if not has_documents:
        return False
    if DOCUMENT_INTENT.search(question):
        return True
    if FOLLOW_UP.search(question.strip()) and history:
        return any(m.get("response_type") == "document_grounded" for m in history[-6:])
    return False
