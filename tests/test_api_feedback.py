from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app.api.feedback import InMemoryFeedbackStore
from backend.app.main import create_app


def test_feedback_records_rating_and_redacts_pii():
    feedback_store = InMemoryFeedbackStore()
    app = create_app(
        embed_fn=lambda texts: [[1.0, 0.0] for _ in texts],
        llm_client=SimpleNamespace(),
        vector_store=[],
        feedback_store=feedback_store,
    )
    client = TestClient(app)

    resp = client.post(
        "/api/feedback",
        json={
            "session_id": "sess-01",
            "message_id": "msg-01",
            "rating": "up",
            "comment": "Terima kasih, email saya budi@telkomuniversity.ac.id",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "recorded"
    assert body["rating"] == "up"
    assert body["id"]

    entries = feedback_store.list_entries()
    assert len(entries) == 1
    assert entries[0]["rating"] == "up"
    assert "budi@telkomuniversity.ac.id" not in (entries[0]["comment"] or "")
    assert "[EMAIL]" in (entries[0]["comment"] or "")


def test_feedback_rejects_invalid_rating():
    app = create_app(
        embed_fn=lambda texts: [[1.0, 0.0] for _ in texts],
        llm_client=SimpleNamespace(),
        vector_store=[],
    )
    client = TestClient(app)

    resp = client.post(
        "/api/feedback",
        json={
            "session_id": "sess-01",
            "message_id": "msg-01",
            "rating": "invalid",
        },
    )
    assert resp.status_code == 422
