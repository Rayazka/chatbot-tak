import time
import uuid

from fastapi import APIRouter, Request, status

from backend.app.schemas import FeedbackRequest, FeedbackResponse
from backend.app.security import redact_pii


class InMemoryFeedbackStore:
    """Menyimpan entri feedback anonim di memori tanpa PII."""

    def __init__(self):
        self._entries = []

    def add(self, session_id: str, message_id: str, rating: str, comment: str | None) -> dict:
        entry = {
            "id": uuid.uuid4().hex,
            "session_id": session_id,
            "message_id": message_id,
            "rating": rating,
            "comment": redact_pii(comment) if comment else None,
            "created_at": int(time.time()),
        }
        self._entries.append(entry)
        return dict(entry)

    def list_entries(self) -> list[dict]:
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
