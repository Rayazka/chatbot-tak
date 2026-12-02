from config.groq_client import make_client
from config.settings import LLM_MODEL, TEMPERATURE
from prompter.build_prompt import FALLBACK_TEXT, build_prompt
from retriever.search import search


def answer(question, embed_fn, client=None, store=None):
    chunks = search(question, embed_fn, store=store)
    messages = build_prompt(question, chunks)
    if messages is None:
        yield FALLBACK_TEXT
        return
    client = client or make_client()
    stream = client.chat.completions.create(
        model=LLM_MODEL,
        messages=messages,
        temperature=TEMPERATURE,
        stream=True,
    )
    for part in stream:
        token = part.choices[0].delta.content or ""
        if token:
            yield token
