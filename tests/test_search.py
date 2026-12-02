from retriever.search import cosine, search


def test_cosine_identical_is_one():
    assert round(cosine([1, 0], [1, 0]), 3) == 1.0


def test_search_filters_low_score_and_inactive():
    store = [
        {"id": "a", "teks": "A", "embedding": [1, 0], "metadata": {"status_aktif": True}},
        {"id": "b", "teks": "B", "embedding": [0, 1], "metadata": {"status_aktif": True}},
        {"id": "c", "teks": "C", "embedding": [1, 0], "metadata": {"status_aktif": False}},
    ]
    result = search("q", lambda texts: [[1, 0] for _ in texts], store=store, min_score=0.5)
    assert [r["id"] for r in result] == ["a"]
    assert result[0]["skor"] == 1.0
