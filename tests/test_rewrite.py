from types import SimpleNamespace

from prompter.rewrite import is_follow_up, rewrite_query


def test_is_follow_up_requires_history():
    assert is_follow_up("kalau angkatan 22 gimana?", []) is False


def test_is_follow_up_detects_contextual_question():
    history = [{"role": "user", "content": "Apa syarat SKPI?"}]
    assert is_follow_up("kalau angkatan 22 gimana?", history) is True
    assert is_follow_up("syaratnya apa saja?", history) is True
    assert is_follow_up("Bagaimana cara mengajukan verifikasi TAK di SITU?", history) is False


def test_rewrite_query_skips_llm_when_standalone():
    class NoCall:
        def create(self, **kwargs):
            raise AssertionError("LLM tidak boleh dipanggil untuk pertanyaan mandiri")

    client = SimpleNamespace(chat=SimpleNamespace(completions=NoCall()))
    q = "Bagaimana cara mengajukan verifikasi TAK di SITU?"
    assert rewrite_query(q, [], client=client) == q
    assert rewrite_query(q, [{"role": "user", "content": "Halo"}], client=client) == q


def test_rewrite_query_uses_history_with_llm():
    captured = {}

    class FakeCompletions:
        def create(self, **kwargs):
            captured["messages"] = kwargs["messages"]
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Apa syarat SKPI untuk angkatan 22?"))]
            )

    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    history = [
        {"role": "user", "content": "Apa syarat SKPI?"},
        {"role": "assistant", "content": "Minimal 60 poin TAK."},
    ]
    rewritten = rewrite_query("kalau angkatan 22 gimana?", history, client=client)
    assert rewritten == "Apa syarat SKPI untuk angkatan 22?"
    assert "Apa syarat SKPI?" in captured["messages"][1]["content"]
