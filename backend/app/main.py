import os
import secrets

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.chat import create_chat_router
from backend.app.api.documents import create_documents_router
from backend.app.api.feedback import InMemoryFeedbackStore, create_feedback_router
from backend.app.api.logs import InMemoryQueryLogStore, create_logs_router
from backend.app.auth import create_auth_router
from chat.memory import InMemorySessionStore


def create_app(
    embed_fn=None,
    llm_client=None,
    vector_store=None,
    memory=None,
    feedback_store=None,
    query_log_store=None,
    admin_password_hash=None,
    auth_secret=None,
) -> FastAPI:
    app = FastAPI(
        title="Chatbot TAK API",
        version="0.1.0",
        description="API layanan RAG Chatbot TAK Telkom University",
    )
    allowed_origins = [
        o.strip()
        for o in os.environ.get(
            "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if o.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.state.embed_fn = embed_fn
    app.state.llm_client = llm_client
    app.state.vector_store = vector_store
    app.state.memory = memory if memory is not None else InMemorySessionStore()
    app.state.feedback_store = (
        feedback_store if feedback_store is not None else InMemoryFeedbackStore()
    )
    app.state.query_log_store = (
        query_log_store if query_log_store is not None else InMemoryQueryLogStore()
    )
    app.state.admin_password_hash = admin_password_hash
    app.state.auth_secret = (
        auth_secret or os.environ.get("AUTH_SECRET") or secrets.token_hex(32)
    )

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    app.include_router(create_auth_router())
    app.include_router(create_chat_router())
    app.include_router(create_feedback_router())
    app.include_router(create_documents_router())
    app.include_router(create_logs_router())
    return app


app = create_app()
