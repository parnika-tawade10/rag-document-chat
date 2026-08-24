from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    upload_date: datetime
    num_chunks: int
    status: str

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    question: str
    document_id: Optional[int] = None  # restrict search to one document if given


class SourceChunk(BaseModel):
    content: str
    filename: str
    chunk_index: int


class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]
