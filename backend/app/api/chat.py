import json
import uuid

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from backend.app.schemas import ChatRequest
from backend.app.security import is_prompt_injection, redact_pii
from chat.answer import answer
from config.groq_client import make_client
from config.settings import EMBED_MODEL
from retriever.tfidf import DEFAULT_VOCAB_PATH, load_tfidf_embedder


def _format_sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _default_embed_fn(client):
    if DEFAULT_VOCAB_PATH.exists():
        return load_tfidf_embedder(DEFAULT_VOCAB_PATH)

    def embed(texts):
        response = client.embeddings.create(model=EMBED_MODEL, input=texts)
        return [item.embedding for item in response.data]

    return embed


def _iter_safe_tokens(token_stream):
    """Buffer per batas spasi agar pola PII lintas-token tetap tersamarkan."""
    pending = ""
    for raw_token in token_stream:
        pending += raw_token
        last_space = max(pending.rfind(" "), pending.rfind("\n"))
        if last_space != -1:
            ready = pending[: last_space + 1]
            pending = pending[last_space + 1 :]
            safe = redact_pii(ready)
            if safe:
                yield safe
    if pending:
        safe = redact_pii(pending)
        if safe:
            yield safe


def create_chat_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["chat"])

    @router.post(
        "/chat",
        summary="Kirim pertanyaan TAK dan terima jawaban streaming SSE beserta sitasi",
        responses={
            200: {"content": {"text/event-stream": {}}},
            400: {"description": "Permintaan ditolak karena terdeteksi prompt injection"},
            422: {"description": "Input tidak valid"},
        },
    )
    def chat_endpoint(payload: ChatRequest, request: Request):
        if is_prompt_injection(payload.message):
            raise HTTPException(
                status_code=400,
                detail="Input ditolak karena terdeteksi pola instruksi tidak sah.",
            )

        state = request.app.state
        client = state.llm_client if state.llm_client is not None else make_client()
        embed_fn = state.embed_fn if state.embed_fn is not None else _default_embed_fn(client)
        safe_question = redact_pii(payload.message)
        message_id = uuid.uuid4().hex

        def event_generator():
            citations = []
            token_stream = answer(
                safe_question,
                embed_fn,
                client=client,
                store=state.vector_store,
                session_id=payload.session_id,
                memory=state.memory,
                citations_out=citations,
            )
            for token in _iter_safe_tokens(token_stream):
                yield _format_sse("token", {"token": token})
            is_answered = len(citations) > 0
            intent = (
                (citations[0].get("bagian") or citations[0].get("sumber") or "umum")
                if is_answered
                else "tidak_terjawab"
            )
            state.query_log_store.record(
                question=safe_question,
                intent=intent,
                status="answered" if is_answered else "failed",
            )
            yield _format_sse("citations", {"citations": citations})
            yield _format_sse(
                "done",
                {"message_id": message_id, "session_id": payload.session_id},
            )

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return router
