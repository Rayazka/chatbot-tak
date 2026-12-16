from chat.memory import InMemorySessionStore
from config.groq_client import make_client
from config.settings import LLM_MODEL, TEMPERATURE
from prompter.build_prompt import FALLBACK_TEXT, build_prompt
from prompter.rewrite import rewrite_query
from retriever.search import search

_DEFAULT_MEMORY = InMemorySessionStore()


def answer(
    question,
    embed_fn,
    client=None,
    store=None,
    session_id=None,
    memory=None,
    rewrite_fn=None,
    citations_out=None,
):
    active_memory = (
        memory if memory is not None else (_DEFAULT_MEMORY if session_id else None)
    )
    history = (
        active_memory.get_history(session_id)
        if active_memory is not None and session_id
        else []
    )
    rewriter = rewrite_fn or rewrite_query
    effective_query = rewriter(question, history, client=client) if history else question

    chunks = search(effective_query, embed_fn, store=store)
    if citations_out is not None:
        seen = set()
        for chunk in chunks:
            meta = chunk.get("metadata", {})
            key = (meta.get("sumber", ""), meta.get("bagian", ""))
            if key not in seen:
                seen.add(key)
                citations_out.append({
                    "sumber": key[0],
                    "bagian": key[1],
                    "skor": chunk.get("skor", 0.0),
                })

    messages = build_prompt(effective_query, chunks, history=history)
    if messages is None:
        yield FALLBACK_TEXT
        if active_memory is not None and session_id:
            active_memory.append_turn(session_id, question, FALLBACK_TEXT)
        return

    client = client or make_client()
    stream = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=TEMPERATURE,
        stream=True,
    )
    collected = []
    for part in stream:
        token = part.choices[0].delta.content or ""
        if token:
            collected.append(token)
            yield token
    if active_memory is not None and session_id:
        active_memory.append_turn(session_id, question, "".join(collected))
