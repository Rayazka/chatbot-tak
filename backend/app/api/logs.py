from collections import Counter
import threading
import time
from typing import Literal
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request

from backend.app.auth import require_admin
from backend.app.schemas import (
    FeedbackSummary,
    IntentCount,
    LogsAnalyticsResponse,
    QueryLogEntry,
    QuestionCount,
)
from backend.app.security import redact_pii, sanitize_text
from backend.app.storage import atomic_write_json, load_json


class InMemoryQueryLogStore:
    """Menyimpan log pertanyaan anonim (tanpa kolom PII) beserta agregasi analitik."""

    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self._lock = threading.RLock()
        self._entries = []
        if self.path is not None:
            loaded = load_json(self.path, [])
            if isinstance(loaded, list):
                self._entries = loaded

    def _save(self):
        if self.path is not None:
            atomic_write_json(self.path, self._entries)

    def record(
        self,
        question: str,
        intent: str,
        status: Literal["answered", "failed"],
    ) -> dict:
        with self._lock:
            clean_question = redact_pii(sanitize_text(question))
            clean_intent = redact_pii(sanitize_text(intent)) or "umum"
            entry = {
                "id": uuid.uuid4().hex,
                "question": clean_question,
                "intent": clean_intent,
                "status": status,
                "created_at": int(time.time()),
            }
            self._entries.append(entry)
            self._save()
            return dict(entry)

    def list_entries(self) -> list[dict]:
        with self._lock:
            return [dict(e) for e in self._entries]

    def aggregate(
        self,
        top_n: int = 5,
        feedback_entries: list[dict] | None = None,
    ) -> LogsAnalyticsResponse:
        with self._lock:
            entries = [dict(e) for e in self._entries]
        total_queries = len(entries)
        answered_count = sum(1 for e in entries if e["status"] == "answered")
        failed_count = total_queries - answered_count

        intent_counts = Counter(e["intent"] for e in entries)
        question_counts = Counter(e["question"] for e in entries)
        failed_counts = Counter(
            e["question"] for e in entries if e["status"] == "failed"
        )

        fb_list = feedback_entries or []
        up_count = sum(1 for f in fb_list if f.get("rating") == "up")
        down_count = sum(1 for f in fb_list if f.get("rating") == "down")

        recent = [QueryLogEntry(**e) for e in reversed(entries[-top_n:])]

        return LogsAnalyticsResponse(
            total_queries=total_queries,
            answered_count=answered_count,
            failed_count=failed_count,
            top_intents=[
                IntentCount(intent=k, count=v)
                for k, v in intent_counts.most_common(top_n)
            ],
            top_questions=[
                QuestionCount(question=k, count=v)
                for k, v in question_counts.most_common(top_n)
            ],
            failed_questions=[
                QuestionCount(question=k, count=v)
                for k, v in failed_counts.most_common(top_n)
            ],
            feedback_summary=FeedbackSummary(
                total=len(fb_list),
                up=up_count,
                down=down_count,
            ),
            recent_logs=recent,
        )


def create_logs_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["logs"])

    @router.get(
        "/logs",
        response_model=LogsAnalyticsResponse,
        summary="Ringkasan analitik pertanyaan anonim dan feedback (admin)",
    )
    def get_logs(
        request: Request,
        top_n: int = Query(default=5, ge=1, le=50),
        _admin: str = Depends(require_admin),
    ):
        log_store: InMemoryQueryLogStore = request.app.state.query_log_store
        feedback_entries = request.app.state.feedback_store.list_entries()
        return log_store.aggregate(top_n=top_n, feedback_entries=feedback_entries)

    return router
