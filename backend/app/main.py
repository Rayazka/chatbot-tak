from fastapi import FastAPI

from backend.app.api.chat import create_chat_router
from backend.app.api.feedback import InMemoryFeedbackStore, create_feedback_router
from chat.memory import InMemorySessionStore


def create_app(
    embed_fn=None,
    llm_client=None,
    vector_store=None,
    memory=None,
    feedback_store=None,
) -> FastAPI:
    app = FastAPI(
        title="Chatbot TAK API",
        version="0.1.0",
        description="API layanan RAG Chatbot TAK Telkom University",
    )
    app.state.embed_fn = embed_fn
    app.state.llm_client = llm_client
    app.state.vector_store = vector_store
    app.state.memory = memory if memory is not None else InMemorySessionStore()
    app.state.feedback_store = (
        feedback_store if feedback_store is not None else InMemoryFeedbackStore()
    )

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    app.include_router(create_chat_router())
    app.include_router(create_feedback_router())
    return app


app = create_app()
