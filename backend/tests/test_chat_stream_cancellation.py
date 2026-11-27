from types import SimpleNamespace

import pytest

from app.database.models import ChatMessage
from app.services import chat_service


@pytest.mark.asyncio
async def test_cancelled_stream_persists_partial_assistant_message(monkeypatch):
    session = SimpleNamespace(id="session-1", updated_at=None)
    monkeypatch.setattr(chat_service, "_prepare_question", lambda *args: _prepared(session))

    async def token_stream(*args):
        yield "Partial response"
        await asyncio.Event().wait()

    monkeypatch.setattr(chat_service, "stream_answer", token_stream)

    class FakeSession:
        def __init__(self): self.added = []; self.commits = 0
        def add(self, value): self.added.append(value)
        def commit(self): self.commits += 1

    import asyncio
    db = FakeSession()
    response = chat_service.stream_question(db, "Question", None, [])
    assert (await anext(response))["type"] == "start"
    assert (await anext(response)) == {"type": "token", "content": "Partial response"}
    await response.aclose()

    assistant_messages = [row for row in db.added if isinstance(row, ChatMessage) and row.role == "assistant"]
    assert len(assistant_messages) == 1
    assert assistant_messages[0].content == "Partial response"
    assert db.commits == 2


async def _prepared(session):
    return session, [], None, [], "general"
