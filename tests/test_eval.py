import pytest

from eval.run_eval import (
    _is_answer_correct,
    _is_faithful_to_context,
    compute_metrics,
    evaluate_offline,
    load_dataset,
    validate_dataset_no_pii,
)


def test_dataset_count_and_no_pii():
    records = load_dataset()
    assert 30 <= len(records) <= 50
    validate_dataset_no_pii(records)


def test_validate_dataset_rejects_pii():
    with pytest.raises(ValueError, match="PII"):
        validate_dataset_no_pii(
            [
                {
                    "id": "bad-1",
                    "question": "Email saya budi@telkomuniversity.ac.id tiket A271125-2",
                    "expected_answer": "x",
                    "expected_sumber": None,
                    "expected_keywords": [],
                    "category": "fallback",
                }
            ]
        )


def test_compute_metrics_and_offline_eval():
    summary = evaluate_offline()
    assert summary["dataset_size"] == 36
    assert summary["pii_violations"] == 0
    assert 0.0 <= summary["context_recall"] <= 1.0
    assert 0.0 <= summary["fallback_accuracy"] <= 1.0
    assert summary["hallucination_rate"] <= 1.0
    assert "answer_accuracy" in summary

    sample = compute_metrics(
        [
            {
                "category": "aturan_sk",
                "recall_hit": True,
                "faithful": True,
                "answer_correct": True,
                "hallucinated": False,
                "fallback_ok": True,
            },
            {
                "category": "fallback",
                "recall_hit": True,
                "faithful": True,
                "answer_correct": True,
                "hallucinated": False,
                "fallback_ok": True,
            },
        ]
    )
    assert sample["context_recall"] == 1.0
    assert sample["faithfulness"] == 1.0
    assert sample["answer_accuracy"] == 1.0
    assert sample["hallucination_rate"] == 0.0


def test_faithfulness_rejects_missing_citation_and_unknown_number():
    chunks = [
        {
            "teks": "Nilai kumulatif minimal TAK adalah 60.",
            "metadata": {"sumber": "SK TAK 2025", "bagian": "Pasal 4"},
        }
    ]
    good = (
        "Nilai kumulatif minimal TAK adalah 60. "
        "[Sumber: SK TAK 2025, Pasal 4]"
    )
    no_citation = "Nilai kumulatif minimal TAK adalah 60."
    wrong_number = (
        "Nilai kumulatif minimal TAK adalah 75. "
        "[Sumber: SK TAK 2025, Pasal 4]"
    )
    assert _is_faithful_to_context(good, chunks) is True
    assert _is_faithful_to_context(no_citation, chunks) is False
    assert _is_faithful_to_context(wrong_number, chunks) is False


def test_answer_correct_requires_all_keywords_and_expected_source():
    chunks = [
        {
            "teks": "Nilai kumulatif minimal 60 dan maksimal 120.",
            "metadata": {"sumber": "SK TAK 2025", "bagian": "Pasal 4"},
        }
    ]
    item = {
        "expected_keywords": ["60", "120"],
        "expected_sumber": "SK TAK 2025",
    }
    complete = (
        "Nilai kumulatif minimal 60 dan maksimal 120. "
        "[Sumber: SK TAK 2025, Pasal 4]"
    )
    missing_one = (
        "Nilai kumulatif minimal 60. [Sumber: SK TAK 2025, Pasal 4]"
    )
    wrong_source = (
        "Nilai kumulatif minimal 60 dan maksimal 120. "
        "[Sumber: TemplateAI.csv, Pasal 4]"
    )
    assert _is_answer_correct(complete, item, chunks) is True
    assert _is_answer_correct(missing_one, item, chunks) is False
    assert _is_answer_correct(wrong_source, item, chunks) is False
