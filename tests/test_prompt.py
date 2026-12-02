from prompter.build_prompt import FALLBACK_TEXT, build_prompt


def test_no_context_uses_fallback():
    assert build_prompt("q", []) is None
    assert "SITU TAK" in FALLBACK_TEXT


def test_prompt_contains_citation_instruction():
    chunks = [{
        "teks": "Nilai minimal 60.",
        "metadata": {"sumber": "SK TAK 2025", "bagian": "Pasal 4"},
    }]
    messages = build_prompt("q", chunks)
    assert "sitasi" in messages[0]["content"].lower()
    assert "Sumber: SK TAK 2025" in messages[1]["content"]
