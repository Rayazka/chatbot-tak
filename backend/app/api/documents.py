import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status

from backend.app.auth import require_admin
from backend.app.schemas import (
    DocumentDeactivateResponse,
    DocumentListResponse,
    DocumentSummary,
    DocumentUploadResponse,
)
from config.groq_client import make_client
from config.settings import EMBED_MODEL
from ingestion.chunker import chunk_markdown, chunk_templates
from ingestion.extract import DocumentExtractionError, extract_text
from retriever.search import load_store, save_store

_ALLOWED_EXTENSIONS = {".md", ".markdown", ".txt", ".csv", ".pdf", ".docx"}
_MAX_UPLOAD_BYTES = 2 * 1024 * 1024


def _ensure_vector_store(state) -> list[dict]:
    if state.vector_store is None:
        store_path = getattr(state, "vector_store_path", None)
        state.vector_store = (
            load_store(store_path)
            if store_path is not None and Path(store_path).exists()
            else []
        )
    return state.vector_store


def _persist_vector_store(state) -> None:
    store_path = getattr(state, "vector_store_path", None)
    if store_path is not None and state.vector_store is not None:
        save_store(state.vector_store, store_path)


def _default_embed_fn(client):
    def embed(texts):
        vectors = []
        for start in range(0, len(texts), 16):
            batch = texts[start : start + 16]
            response = client.embeddings.create(model=EMBED_MODEL, input=batch)
            vectors.extend(item.embedding for item in response.data)
        return vectors

    return embed


def create_documents_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["documents"])

    @router.get(
        "/documents",
        response_model=DocumentListResponse,
        summary="Daftar dokumen beserta status aktif dan jumlah chunk (admin)",
    )
    def list_documents(request: Request, _admin: str = Depends(require_admin)):
        store = _ensure_vector_store(request.app.state)
        grouped = {}
        for record in store:
            meta = record.get("metadata", {})
            doc_id = meta.get("doc_id") or meta.get("sumber", "unknown")
            entry = grouped.get(doc_id)
            if entry is None:
                grouped[doc_id] = {
                    "doc_id": doc_id,
                    "sumber": meta.get("sumber", doc_id),
                    "jenis": meta.get("jenis", "sk_tak"),
                    "tahun_berlaku": int(meta.get("tahun_berlaku", 2025)),
                    "status_aktif": bool(meta.get("status_aktif", True)),
                    "chunk_count": 1,
                }
            else:
                entry["chunk_count"] += 1
                entry["status_aktif"] = entry["status_aktif"] or bool(
                    meta.get("status_aktif", True)
                )
        return DocumentListResponse(
            documents=[DocumentSummary(**doc) for doc in grouped.values()]
        )

    @router.post(
        "/documents",
        response_model=DocumentUploadResponse,
        status_code=status.HTTP_201_CREATED,
        summary="Unggah dokumen MD/TXT/CSV/PDF/DOCX, buat chunk dan embedding (admin)",
    )
    async def upload_document(
        request: Request,
        file: UploadFile = File(...),
        sumber: str | None = Form(default=None, max_length=200),
        tahun_berlaku: int = Form(default=2025, ge=2000, le=2100),
        _admin: str = Depends(require_admin),
    ):
        filename = file.filename or "dokumen.md"
        ext = Path(filename).suffix.lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail=f"Format file '{ext or 'unknown'}' belum didukung. Gunakan .md, .txt, .csv, .pdf, atau .docx.",
            )

        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="File kosong tidak dapat diproses.",
            )
        if len(raw_bytes) > _MAX_UPLOAD_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Ukuran file melebihi batas 2 MB.",
            )

        try:
            text, is_template = extract_text(ext, raw_bytes)
        except DocumentExtractionError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc

        source_name = (sumber or Path(filename).stem).strip() or filename
        if is_template:
            chunks, _ = chunk_templates(text)
        else:
            chunks = chunk_markdown(text, source=source_name)

        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Tidak ada potongan teks valid yang dapat diekstrak dari dokumen.",
            )

        doc_id = f"doc-{uuid.uuid4().hex[:12]}"
        for idx, chunk in enumerate(chunks, start=1):
            chunk["id"] = f"{doc_id}-{idx:04d}"
            chunk["metadata"]["doc_id"] = doc_id
            chunk["metadata"]["sumber"] = source_name
            chunk["metadata"]["bagian"] = chunk["metadata"].get("bagian") or source_name
            chunk["metadata"]["tahun_berlaku"] = tahun_berlaku
            chunk["metadata"]["status_aktif"] = True

        state = request.app.state
        if state.embed_fn is not None:
            embed_fn = state.embed_fn
        else:
            client = state.llm_client if state.llm_client is not None else make_client()
            embed_fn = _default_embed_fn(client)

        vectors = embed_fn([c["teks"] for c in chunks])
        store = _ensure_vector_store(state)
        added = 0
        errors = 0
        for chunk, vector in zip(chunks, vectors):
            if vector is None:
                errors += 1
                continue
            chunk["embedding"] = vector
            store.append(chunk)
            added += 1
        if added:
            _persist_vector_store(state)

        return DocumentUploadResponse(
            doc_id=doc_id,
            sumber=source_name,
            tahun_berlaku=tahun_berlaku,
            status_aktif=True,
            chunks_added=added,
            errors=errors,
        )

    def _set_status(request: Request, doc_id: str, active: bool):
        store = _ensure_vector_store(request.app.state)
        updated = 0
        for record in store:
            meta = record.get("metadata", {})
            if meta.get("doc_id") == doc_id or meta.get("sumber") == doc_id:
                meta["status_aktif"] = active
                updated += 1
        if updated == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dokumen '{doc_id}' tidak ditemukan.",
            )
        _persist_vector_store(request.app.state)
        return DocumentDeactivateResponse(
            doc_id=doc_id,
            status_aktif=active,
            chunks_updated=updated,
        )

    @router.patch(
        "/documents/{doc_id}/deactivate",
        response_model=DocumentDeactivateResponse,
        summary="Nonaktifkan dokumen agar tidak muncul di hasil retrieval (admin)",
    )
    def deactivate_document(
        doc_id: str,
        request: Request,
        _admin: str = Depends(require_admin),
    ):
        return _set_status(request, doc_id, False)

    @router.patch(
        "/documents/{doc_id}/activate",
        response_model=DocumentDeactivateResponse,
        summary="Aktifkan kembali dokumen yang sebelumnya dinonaktifkan (admin)",
    )
    def activate_document(
        doc_id: str,
        request: Request,
        _admin: str = Depends(require_admin),
    ):
        return _set_status(request, doc_id, True)

    return router
