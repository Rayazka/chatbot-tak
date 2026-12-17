import hashlib
import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app.main import create_app
from chat.memory import InMemorySessionStore


def _parse_sse(raw_text):
    events = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        event_name = "message"
        data_line = ""
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_line = line.split(":", 1)[1].strip()
        events.append((event_name, json.loads(data_line)))
    return events


def _make_test_app(store=None):
    class FakeCompletions:
        def create(self, **kwargs):
            return [
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t))])
                for t in ["Aturan ", "terbaru."]
            ]

    admin_hash = hashlib.sha256(b"rahasia-admin").hexdigest()
    return create_app(
        embed_fn=lambda texts: [[1.0, 0.0] for _ in texts],
        llm_client=SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions())),
        vector_store=store if store is not None else [],
        memory=InMemorySessionStore(),
        admin_password_hash=admin_hash,
        auth_secret="test-auth-secret",
    )


def test_documents_requires_admin_role():
    app = _make_test_app()
    client = TestClient(app)

    # Tanpa token -> 401
    assert client.get("/api/documents").status_code == 401
    assert (
        client.post(
            "/api/documents",
            files={"file": ("doc.md", b"## Pasal 1\nIsi", "text/markdown")},
        ).status_code
        == 401
    )
    assert client.patch("/api/documents/doc-1/deactivate").status_code == 401

    # Login admin dengan password salah -> 401
    bad_login = client.post(
        "/api/auth/login",
        json={"role": "admin", "password": "salah"},
    )
    assert bad_login.status_code == 401

    # Login sebagai mahasiswa -> token valid tapi ditolak 403 di endpoint admin
    mhs_login = client.post("/api/auth/login", json={"role": "mahasiswa"})
    assert mhs_login.status_code == 200
    mhs_headers = {"Authorization": f"Bearer {mhs_login.json()['access_token']}"}

    assert client.get("/api/documents", headers=mhs_headers).status_code == 403
    assert (
        client.post(
            "/api/documents",
            headers=mhs_headers,
            files={"file": ("doc.md", b"## Pasal 1\nIsi", "text/markdown")},
        ).status_code
        == 403
    )
    assert client.patch("/api/documents/doc-1/deactivate", headers=mhs_headers).status_code == 403


def test_admin_upload_and_list_documents():
    app = _make_test_app()
    client = TestClient(app)

    login = client.post(
        "/api/auth/login",
        json={"role": "admin", "password": "rahasia-admin"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    md_resp = client.post(
        "/api/documents",
        headers=headers,
        files={"file": ("sk_baru.md", b"## Pasal 1\nPoin minimal 60.\n\n## Pasal 2\nSyarat SKPI.", "text/markdown")},
        data={"sumber": "SK TAK Revisi 2025", "tahun_berlaku": "2025"},
    )
    assert md_resp.status_code == 201
    md_body = md_resp.json()
    assert md_body["chunks_added"] == 2
    assert md_body["status_aktif"] is True
    assert md_body["doc_id"]

    csv_resp = client.post(
        "/api/documents",
        headers=headers,
        files={
            "file": (
                "template_baru.csv",
                b"No.;Kategori Kendala Paling Umum;Template Balasan (Siap Digunakan)\n1;SKPI;Balasan resmi.\n",
                "text/csv",
            )
        },
        data={"sumber": "Template Baru", "tahun_berlaku": "2025"},
    )
    assert csv_resp.status_code == 201
    assert csv_resp.json()["chunks_added"] == 1

    list_resp = client.get("/api/documents", headers=headers)
    assert list_resp.status_code == 200
    docs = list_resp.json()["documents"]
    assert len(docs) == 2
    assert {d["sumber"] for d in docs} == {"SK TAK Revisi 2025", "Template Baru"}


def test_deactivated_document_excluded_from_retrieval():
    app = _make_test_app()
    client = TestClient(app)

    login = client.post(
        "/api/auth/login",
        json={"role": "admin", "password": "rahasia-admin"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    up = client.post(
        "/api/documents",
        headers=headers,
        files={"file": ("sk_uji.md", b"## Pasal 9\nAturan baru poin 75.", "text/markdown")},
        data={"sumber": "SK Uji", "tahun_berlaku": "2025"},
    )
    doc_id = up.json()["doc_id"]

    # Sebelum dinonaktifkan: chat mengembalikan sitasi SK Uji
    chat_before = client.post(
        "/api/chat",
        json={"session_id": "sess-doc-1", "message": "Berapa aturan baru poin?"},
    )
    events_before = _parse_sse(chat_before.text)
    citations_before = [p["citations"] for n, p in events_before if n == "citations"][0]
    assert len(citations_before) == 1
    assert citations_before[0]["sumber"] == "SK Uji"

    # Nonaktifkan dokumen
    deact = client.patch(f"/api/documents/{doc_id}/deactivate", headers=headers)
    assert deact.status_code == 200
    assert deact.json()["status_aktif"] is False
    assert deact.json()["chunks_updated"] == 1

    # Setelah dinonaktifkan: dokumen tidak muncul pada retrieval -> fallback
    chat_after = client.post(
        "/api/chat",
        json={"session_id": "sess-doc-2", "message": "Berapa aturan baru poin?"},
    )
    events_after = _parse_sse(chat_after.text)
    tokens_after = "".join(p["token"] for n, p in events_after if n == "token")
    citations_after = [p["citations"] for n, p in events_after if n == "citations"][0]
    assert citations_after == []
    assert "belum tersedia" in tokens_after


def test_upload_rejects_unsupported_file_type():
    app = _make_test_app()
    client = TestClient(app)
    login = client.post(
        "/api/auth/login",
        json={"role": "admin", "password": "rahasia-admin"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    resp = client.post(
        "/api/documents",
        headers=headers,
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
    )
    assert resp.status_code == 415


def test_admin_upload_accepts_pdf_and_docx():
    from io import BytesIO

    from docx import Document

    from tests.test_extract import _minimal_pdf

    app = _make_test_app()
    client = TestClient(app)
    login = client.post(
        "/api/auth/login",
        json={"role": "admin", "password": "rahasia-admin"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    pdf_resp = client.post(
        "/api/documents",
        headers=headers,
        files={
            "file": (
                "aturan.pdf",
                _minimal_pdf("Nilai minimal TAK 60"),
                "application/pdf",
            )
        },
        data={"sumber": "PDF Uji", "tahun_berlaku": "2025"},
    )
    assert pdf_resp.status_code == 201
    assert pdf_resp.json()["chunks_added"] >= 1

    document = Document()
    document.add_heading("Pasal 7", level=2)
    document.add_paragraph("Sanksi pemalsuan dokumen TAK.")
    buffer = BytesIO()
    document.save(buffer)
    docx_resp = client.post(
        "/api/documents",
        headers=headers,
        files={
            "file": (
                "aturan.docx",
                buffer.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"sumber": "DOCX Uji", "tahun_berlaku": "2025"},
    )
    assert docx_resp.status_code == 201
    assert docx_resp.json()["chunks_added"] >= 1

    docs = client.get("/api/documents", headers=headers).json()["documents"]
    assert {d["sumber"] for d in docs} == {"PDF Uji", "DOCX Uji"}
