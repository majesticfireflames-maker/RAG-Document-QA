from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum

class DocumentStatus(str, Enum):
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"

class Document(BaseModel):
    id: str
    filename: str
    status: DocumentStatus
    chunk_count: Optional[int] = None
    created_at: datetime
    updated_at: datetime

class SourceReference(BaseModel):
    content: str
    page: Optional[int] = None
    chunk_id: int
    score: float

class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=10)

class QuestionResponse(BaseModel):
    answer: str
    sources: List[SourceReference]
    confidence_score: Optional[float] = None
    processing_time: float

class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: DocumentStatus
    chunk_count: int
    message: str