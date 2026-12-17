import hashlib
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app.main import create_app


class FakeCompletions:
    def create(self, **kwargs):
        return [
            SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t))])
            for t in ["Jawaban ", "uji."]
        ]


def _app(data_dir):
    return create_app(
        embed_fn=lambda texts: [[1.0, 0.0] for _ in texts],
        llm_client=SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions())),
        admin_password_hash=hashlib.sha256(b"rahasia-admin").hexdigest(),
        auth_secret="test-auth-secret",
        data_dir=data_dir,
    )


def _login(client):
    token = client.post(
        "/api/auth/login", json={"role": "admin", "password": "rahasia-admin"}
    ).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_documents_logs_feedback_and_sessions_survive_restart(tmp_path):
    app = _app(tmp_path)
    client = TestClient(app)
    headers = _login(client)

    upload = client.post(
        "/api/documents",
        headers=headers,
        files={"file": ("aturan.md", b"## Pasal 1\nAturan uji poin 77.", "text/markdown")},
        data={"sumber": "SK Uji Persisten", "tahun_berlaku": "2025"},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["doc_id"]

    chat = client.post(
        "/api/chat",
        json={"session_id": "sess-persist", "message": "Apa aturan uji poin 77?"},
    )
    assert chat.status_code == 200
    assert "SK Uji Persisten" in chat.text

    feedback = client.post(
        "/api/feedback",
        json={"session_id": "sess-persist", "message_id": "msg-1", "rating": "up"},
    )
    assert feedback.status_code == 201

    deactivate = client.patch(f"/api/documents/{doc_id}/deactivate", headers=headers)
    assert deactivate.status_code == 200

    assert (tmp_path / "store.json").exists()
    assert (tmp_path / "sessions.json").exists()
    assert (tmp_path / "feedback.json").exists()
    assert (tmp_path / "query_logs.json").exists()
    assert "@" not in (tmp_path / "store.json").read_text(encoding="utf-8")

    # Restart: instance baru membaca data yang sama dari disk.
    app2 = _app(tmp_path)
    client2 = TestClient(app2)
    headers2 = _login(client2)

    docs = client2.get("/api/documents", headers=headers2).json()["documents"]
    assert len(docs) == 1
    assert docs[0]["doc_id"] == doc_id
    assert docs[0]["status_aktif"] is False

    logs = client2.get("/api/logs", headers=headers2).json()
    assert logs["total_queries"] == 1
    assert logs["answered_count"] == 1
    assert logs["feedback_summary"] == {"total": 1, "up": 1, "down": 0}
    assert len(app2.state.memory.get_history("sess-persist")) == 2

    activate = client2.patch(f"/api/documents/{doc_id}/activate", headers=headers2)
    assert activate.status_code == 200
    assert activate.json()["status_aktif"] is True
    docs_after = client2.get("/api/documents", headers=headers2).json()["documents"]
    assert docs_after[0]["status_aktif"] is True


def test_non_admin_cannot_activate_document(tmp_path):
    app = _app(tmp_path)
    client = TestClient(app)
    assert client.patch("/api/documents/doc-1/activate").status_code == 401
    token = client.post("/api/auth/login", json={"role": "mahasiswa"}).json()["access_token"]
    assert (
        client.patch(
            "/api/documents/doc-1/activate",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 403
    )
