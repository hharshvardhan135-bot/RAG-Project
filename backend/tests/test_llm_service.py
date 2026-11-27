import json

import pytest

from app.services import llm_service


@pytest.mark.asyncio
async def test_general_generation_has_no_document_context(monkeypatch):
    captured = {}

    class Response:
        def raise_for_status(self): pass
        def json(self): return {"message": {"content": "Python is a programming language."}}

    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def post(self, url, json): captured.update(json); return Response()

    monkeypatch.setattr(llm_service.httpx, "AsyncClient", Client)
    answer = await llm_service.generate_answer("What is Python?")
    assert answer.startswith("Python")
    assert captured["messages"][0]["content"] == llm_service.GENERAL_SYSTEM
    assert not any("Retrieved context" in m["content"] for m in captured["messages"])


@pytest.mark.asyncio
async def test_stream_generation_enables_ollama_streaming_and_yields_tokens(monkeypatch):
    captured = {}

    class Response:
        def raise_for_status(self): pass
        async def aiter_lines(self):
            yield json.dumps({"message": {"content": "Hello"}, "done": False})
            yield json.dumps({"message": {"content": " there."}, "done": True})

    class StreamContext:
        async def __aenter__(self): return Response()
        async def __aexit__(self, *args): pass

    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        def stream(self, method, url, json): captured.update(json); return StreamContext()

    monkeypatch.setattr(llm_service.httpx, "AsyncClient", Client)
    tokens = [token async for token in llm_service.stream_answer("Say hello")]
    assert captured["stream"] is True
    assert tokens == ["Hello", " there."]
