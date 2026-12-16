import hashlib
import re
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app.main import create_app
from chat.memory import InMemorySessionStore

_EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_TICKET_PATTERN = re.compile(r"\b(?:[A-Z]\d{6}-\d+|(?:TKT|TICKET|INC|REQ)[-_]?\d{4,})\b")


def _make_test_app():
    class FakeCompletions:
        def create(self, **kwargs):
            return [
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t))])
                for t in ["Minimal ", "60 poin."]
            ]

    def embed_fn(texts):
        return [
            [0.0, 1.0] if "beasiswa luar negeri" in t.lower() else [1.0, 0.0]
            for t in texts
        ]

    store = [
        {
            "id": "sk-0001",
            "teks": "Syarat SKPI minimal 60 poin TAK.",
            "embedding": [1.0, 0.0],
            "metadata": {"sumber": "SK TAK 2025", "bagian": "SKPI", "status_aktif": True},
        }
    ]
    admin_hash = hashlib.sha256(b"rahasia-admin").hexdigest()
    return create_app(
        embed_fn=embed_fn,
        llm_client=SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions())),
        vector_store=store,
        memory=InMemorySessionStore(),
        admin_password_hash=admin_hash,
        auth_secret="test-auth-secret",
    )


def test_logs_endpoint_rejects_non_admin():
    app = _make_test_app()
    client = TestClient(app)

    assert client.get("/api/logs").status_code == 401

    mhs_token = client.post("/api/auth/login", json={"role": "mahasiswa"}).json()["access_token"]
    assert (
        client.get("/api/logs", headers={"Authorization": f"Bearer {mhs_token}"}).status_code
        == 403
    )


def test_logs_aggregates_intents_failed_questions_feedback_and_masks_pii():
    app = _make_test_app()
    client = TestClient(app)

    # 2 pertanyaan berhasil dijawab (memuat PII email & Ticket ID untuk menguji anonimisasi)
    client.post(
        "/api/chat",
        json={
            "session_id": "s1",
            "message": "Apa syarat SKPI untuk mhs@student.telkomuniversity.ac.id?",
        },
    )
    client.post(
        "/api/chat",
        json={
            "session_id": "s2",
            "message": "Apa syarat SKPI tiket A271125-2?",
        },
    )
    # 1 pertanyaan gagal dijawab (fallback)
    client.post(
        "/api/chat",
        json={
            "session_id": "s3",
            "message": "Bagaimana syarat beasiswa luar negeri?",
        },
    )

    # Catat feedback up dan down
    client.post(
        "/api/feedback",
        json={"session_id": "s1", "message_id": "m1", "rating": "up"},
    )
    client.post(
        "/api/feedback",
        json={"session_id": "s3", "message_id": "m2", "rating": "down"},
    )

    admin_token = client.post(
        "/api/auth/login", json={"role": "admin", "password": "rahasia-admin"}
    ).json()["access_token"]
    resp = client.get("/api/logs?top_n=5", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    body = resp.json()

    assert body["total_queries"] == 3
    assert body["answered_count"] == 2
    assert body["failed_count"] == 1
    assert body["top_intents"][0] == {"intent": "SKPI", "count": 2}
    assert len(body["failed_questions"]) == 1
    assert "beasiswa luar negeri" in body["failed_questions"][0]["question"]
    assert body["feedback_summary"] == {"total": 2, "up": 1, "down": 1}

    # Pastikan tidak ada email, Ticket ID (termasuk A271125-2), atau session_id di log
    raw_json = resp.text
    assert not _EMAIL_PATTERN.search(raw_json)
    assert not _TICKET_PATTERN.search(raw_json)
    assert "session_id" not in raw_json
