from types import SimpleNamespace

from chat.answer import answer
from chat.memory import InMemorySessionStore


class FakeCompletions:
    def create(self, **kwargs):
        return [
            SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t))])
            for t in ["Nilai", " minimal", " 60."]
        ]


def test_answer_streams_tokens():
    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    store = [{
        "id": "a",
        "teks": "Nilai minimal TAK 60.",
        "embedding": [1, 0],
        "metadata": {"sumber": "SK TAK 2025", "bagian": "Pasal 4", "status_aktif": True},
    }]
    out = "".join(answer("q", lambda texts: [[1, 0] for _ in texts], client=client, store=store))
    assert out == "Nilai minimal 60."


def test_answer_fallback_without_llm_call():
    class NoCall:
        def create(self, **kwargs):
            raise AssertionError("LLM tidak boleh dipanggil saat tanpa konteks")

    client = SimpleNamespace(chat=SimpleNamespace(completions=NoCall()))
    out = "".join(answer("q", lambda texts: [[0, 1] for _ in texts], client=client, store=[]))
    assert "belum tersedia" in out


def test_answer_two_turns_rewrites_query_and_isolates_sessions():
    recorded_queries = []
    recorded_messages = []

    class MultiTurnCompletions:
        def create(self, **kwargs):
            recorded_messages.append(kwargs["messages"])
            if not kwargs.get("stream", False):
                return SimpleNamespace(
                    choices=[
                        SimpleNamespace(
                            message=SimpleNamespace(
                                content="Apa syarat SKPI untuk angkatan 22?"
                            )
                        )
                    ]
                )
            return [
                SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t))])
                for t in ["Syarat ", "berlaku."]
            ]

    client = SimpleNamespace(chat=SimpleNamespace(completions=MultiTurnCompletions()))
    memory = InMemorySessionStore(ttl_seconds=300, max_turns=5)
    store = [{
        "id": "a",
        "teks": "Syarat SKPI minimal 60 poin TAK.",
        "embedding": [1, 0],
        "metadata": {"sumber": "SK TAK 2025", "bagian": "Pasal 4", "status_aktif": True},
    }]

    def embed_fn(texts):
        recorded_queries.extend(texts)
        return [[1, 0] for _ in texts]

    out1 = "".join(
        answer("Apa syarat SKPI?", embed_fn, client=client, store=store, session_id="s1", memory=memory)
    )
    out2 = "".join(
        answer("kalau angkatan 22 gimana?", embed_fn, client=client, store=store, session_id="s1", memory=memory)
    )
    out_other = "".join(
        answer("kalau angkatan 22 gimana?", embed_fn, client=client, store=store, session_id="s2", memory=memory)
    )

    assert out1 == "Syarat berlaku."
    assert out2 == "Syarat berlaku."
    assert out_other == "Syarat berlaku."
    assert recorded_queries == [
        "Apa syarat SKPI?",
        "Apa syarat SKPI untuk angkatan 22?",
        "kalau angkatan 22 gimana?",
    ]
    # Sesi s1 giliran ke-2 membawa riwayat giliran ke-1; sesi s2 tidak membawa riwayat s1
    assert any(m["content"] == "Apa syarat SKPI?" for m in recorded_messages[2])
    assert not any(m["content"] == "Apa syarat SKPI?" for m in recorded_messages[3])
