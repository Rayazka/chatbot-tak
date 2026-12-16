import uuid

from chat.answer import answer
from chat.memory import InMemorySessionStore
from config.groq_client import make_client
from config.settings import EMBED_MODEL


def run():
    client = make_client()
    memory = InMemorySessionStore()
    session_id = uuid.uuid4().hex

    def embed_fn(texts):
        response = client.embeddings.create(model=EMBED_MODEL, input=texts)
        return [item.embedding for item in response.data]

    print("Chatbot TAK. Ketik 'keluar' untuk berhenti.")
    while True:
        question = input("\nKamu: ").strip()
        if not question:
            continue
        if question.lower() in {"keluar", "exit", "quit"}:
            break
        if len(question) > 1000:
            print("Pertanyaan terlalu panjang.")
            continue
        print("Bot: ", end="", flush=True)
        for token in answer(
            question,
            embed_fn,
            client=client,
            session_id=session_id,
            memory=memory,
        ):
            print(token, end="", flush=True)
        print()


if __name__ == "__main__":
    run()
