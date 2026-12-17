import threading
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Request, status

from backend.app.schemas import FeedbackRequest, FeedbackResponse
from backend.app.security import redact_pii
from backend.app.storage import atomic_write_json, load_json


class InMemoryFeedbackStore:
    """Menyimpan entri feedback anonim tanpa PII, dengan opsi file JSON."""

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

    def add(self, session_id: str, message_id: str, rating: str, comment: str | None) -> dict:
        with self._lock:
            entry = {
                "id": uuid.uuid4().hex,
                "session_id": session_id,
                "message_id": message_id,
                "rating": rating,
                "comment": redact_pii(comment) if comment else None,
                "created_at": int(time.time()),
            }
            self._entries.append(entry)
            self._save()
            return dict(entry)

    def list_entries(self) -> list[dict]:
        with self._lock:
            return [dict(e) for e in self._entries]


def create_feedback_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["feedback"])

    @router.post(
        "/feedback",
        response_model=FeedbackResponse,
        status_code=status.HTTP_201_CREATED,
        summary="Catat umpan balik jempol atas/bawah untuk suatu balasan",
    )
    def feedback_endpoint(payload: FeedbackRequest, request: Request):
        store: InMemoryFeedbackStore = request.app.state.feedback_store
        entry = store.add(
            session_id=payload.session_id,
            message_id=payload.message_id,
            rating=payload.rating,
            comment=payload.comment,
        )
        return FeedbackResponse(
            status="recorded",
            id=entry["id"],
            rating=entry["rating"],
        )

    return router
