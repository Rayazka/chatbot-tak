from typing import Literal

from pydantic import BaseModel, Field, field_validator

from backend.app.security import sanitize_text


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    message: str = Field(..., min_length=1, max_length=1000)

    @field_validator("message", mode="before")
    @classmethod
    def _clean_message(cls, value):
        if not isinstance(value, str):
            raise ValueError("message harus berupa teks")
        cleaned = sanitize_text(value)
        if not cleaned:
            raise ValueError("message tidak boleh kosong")
        return cleaned


class CitationItem(BaseModel):
    sumber: str
    bagian: str
    skor: float


class FeedbackRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    message_id: str = Field(..., min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")
    rating: Literal["up", "down"]
    comment: str | None = Field(default=None, max_length=500)

    @field_validator("comment", mode="before")
    @classmethod
    def _clean_comment(cls, value):
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("comment harus berupa teks")
        cleaned = sanitize_text(value)
        return cleaned or None


class FeedbackResponse(BaseModel):
    status: str
    id: str
    rating: Literal["up", "down"]


class LoginRequest(BaseModel):
    role: Literal["mahasiswa", "admin"]
    password: str | None = Field(default=None, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Literal["mahasiswa", "admin"]


class DocumentSummary(BaseModel):
    doc_id: str
    sumber: str
    jenis: str
    tahun_berlaku: int
    status_aktif: bool
    chunk_count: int


class DocumentListResponse(BaseModel):
    documents: list[DocumentSummary]


class DocumentUploadResponse(BaseModel):
    doc_id: str
    sumber: str
    tahun_berlaku: int
    status_aktif: bool
    chunks_added: int
    errors: int


class DocumentDeactivateResponse(BaseModel):
    doc_id: str
    status_aktif: bool
    chunks_updated: int


class QueryLogEntry(BaseModel):
    id: str
    question: str
    intent: str
    status: Literal["answered", "failed"]
    created_at: int


class IntentCount(BaseModel):
    intent: str
    count: int


class QuestionCount(BaseModel):
    question: str
    count: int


class FeedbackSummary(BaseModel):
    total: int
    up: int
    down: int


class LogsAnalyticsResponse(BaseModel):
    total_queries: int
    answered_count: int
    failed_count: int
    top_intents: list[IntentCount]
    top_questions: list[QuestionCount]
    failed_questions: list[QuestionCount]
    feedback_summary: FeedbackSummary
    recent_logs: list[QueryLogEntry]
