from types import SimpleNamespace

from chat.answer import answer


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
