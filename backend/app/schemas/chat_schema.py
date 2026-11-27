from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SourceReference(BaseModel):
    document_id: str
    filename: str
    page_number: int
    chunk_index: int
    relevant_text: str


class ChatRequest(BaseModel):
    session_id: str | None = None
    question: str = Field(min_length=1, max_length=8000)
    document_ids: list[str] = Field(default_factory=list)


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    response_type: str
    sources: list[SourceReference] = Field(default_factory=list)


class SessionCreate(BaseModel):
    title: str = Field(default="New chat", max_length=200)


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class MessageOut(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    response_type: str | None
    sources: list[SourceReference] = Field(default_factory=list)
    created_at: datetime
