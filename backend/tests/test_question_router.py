from app.services.question_router import should_use_documents


def test_document_intent_uses_rag():
    assert should_use_documents("What does the PDF say about risks?", True, [])


def test_general_question_does_not_force_rag():
    assert not should_use_documents("What is the difference between SQL and NoSQL?", True, [])


def test_ambiguous_follow_up_uses_document_history():
    history = [{"role": "assistant", "response_type": "document_grounded"}]
    assert should_use_documents("What about its advantages?", True, history)
    assert not should_use_documents("What about its advantages?", True, [])
