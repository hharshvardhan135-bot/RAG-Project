from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    filename: str
    original_filename: str
    file_size: int
    metadata: dict[str, Any] = Field(default_factory=dict)
    status: str
    created_at: datetime


class UploadOut(DocumentOut):
    message: str
