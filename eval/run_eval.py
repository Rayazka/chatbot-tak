import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import re
from types import SimpleNamespace

from chat.answer import answer
from config.groq_client import make_client
from config.settings import EMBED_MODEL, SOURCE_CSV, SOURCE_MD, STORE_PATH
from ingestion.chunker import chunk_markdown, chunk_templates
from prompter.build_prompt import FALLBACK_TEXT
from retriever.search import load_store, search
from retriever.tfidf import DEFAULT_VOCAB_PATH, load_tfidf_embedder

DEFAULT_DATASET_PATH = Path("eval/dataset.jsonl")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_TICKET_RE = re.compile(
    r"\b(?:[A-Z]\d{6}-\d+|(?:TKT|TICKET|INC|REQ)[-_]?\d{4,})\b", re.IGNORECASE
)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+62|62|08)\d{8,12}(?!\d)")
_STOPWORDS = {
    "yang", "dan", "atau", "untuk", "dengan", "dari", "pada", "dalam", "adalah",
    "akan", "dapat", "bisa", "ini", "itu", "atau", "juga", "serta", "oleh", "ke",
    "di", "sebagai", "sesuai", "berdasarkan", "the", "and", "for", "with", "that",
    "this", "dari", "jika", "maka", "harus", "wajib", "mahasiswa", "tak", "adalah",
    "yaitu", "seperti", "secara", "tidak", "bukan", "ada", "kepada", "bagi",
}


def load_dataset(path=None):
    target = Path(path or DEFAULT_DATASET_PATH)
    records = []
    for line in target.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def validate_dataset_no_pii(records):
    for rec in records:
        blob = json.dumps(rec, ensure_ascii=False)
        if _EMAIL_RE.search(blob) or _TICKET_RE.search(blob) or _PHONE_RE.search(blob):
            raise ValueError(f"Terdeteksi pola PII pada item evaluasi {rec.get('id')}")


def _tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _keyword_present(keyword, text):
    keyword = str(keyword).strip().lower()
    if not keyword:
        return True
    text_lower = text.lower()
    if re.fullmatch(r"[\d.,]+", keyword):
        return re.search(rf"(?<!\d){re.escape(keyword)}(?!\d)", text_lower) is not None
    if re.fullmatch(r"[a-z0-9]+", keyword):
        return re.search(rf"\b{re.escape(keyword)}\b", text_lower) is not None
    return keyword in text_lower


def _chunk_text(chunks):
    return "\n".join(
        f"{c.get('teks', '')} "
        f"{c.get('metadata', {}).get('sumber', '')} "
        f"{c.get('metadata', {}).get('bagian', '')}"
        for c in chunks
    )


def _build_offline_embedder(records):
    doc_freq = Counter()
    for r in records:
        doc_freq.update(set(_tokenize(r["teks"])))
    vocab = sorted(doc_freq.keys())
    index = {tok: i for i, tok in enumerate(vocab)}
    n_docs = max(len(records), 1)
    idf = {tok: math.log((n_docs + 1) / (doc_freq[tok] + 1)) + 1.0 for tok in vocab}

    def embed(texts):
        vectors = []
        for text in texts:
            vec = [0.0] * len(vocab)
            counts = Counter(_tokenize(text))
            for tok, cnt in counts.items():
                if tok in index:
                    vec[index[tok]] = cnt * idf[tok]
            vectors.append(vec)
        return vectors

    return embed


def _recall_hit(item, chunks):
    if not chunks:
        return False
    combined = _chunk_text(chunks)
    keywords = item.get("expected_keywords") or []
    if not keywords:
        return True
    return any(_keyword_present(kw, combined) for kw in keywords)


def _is_faithful_to_context(response_text, chunks):
    """Cek sitasi, angka, dan cukup banyak kata isi jawaban berasal dari konteks."""
    if not chunks or not response_text.strip():
        return False
    context_text = _chunk_text(chunks).lower()
    resp_lower = response_text.lower()
    if "[sumber:" not in resp_lower:
        return False
    resp_nums = set(re.findall(r"\b\d+(?:[.,]\d+)?\b", resp_lower))
    ctx_nums = set(re.findall(r"\b\d+(?:[.,]\d+)?\b", context_text))
    if resp_nums and not resp_nums.issubset(ctx_nums):
        return False
    body = re.sub(r"\[sumber:[^\]]*\]", "", resp_lower)
    resp_tokens = {
        tok for tok in _tokenize(body)
        if len(tok) >= 3 and tok not in _STOPWORDS
    }
    if not resp_tokens:
        return True
    context_tokens = set(_tokenize(context_text))
    overlap = len(resp_tokens & context_tokens) / len(resp_tokens)
    return overlap >= 0.6


def _is_answer_correct(response_text, item, chunks):
    """Cek faithfulness, sumber yang diharapkan, dan seluruh kata kunci jawaban."""
    if not _is_faithful_to_context(response_text, chunks):
        return False
    context_text = _chunk_text(chunks)
    keywords = item.get("expected_keywords") or []
    if any(not _keyword_present(kw, response_text) for kw in keywords):
        return False
    if any(not _keyword_present(kw, context_text) for kw in keywords):
        return False
    expected_source = item.get("expected_sumber")
    if expected_source and expected_source.lower() not in response_text.lower():
        return False
    return True


def compute_metrics(results):
    total = len(results)
    in_scope = [r for r in results if r["category"] != "fallback"]
    fallback_items = [r for r in results if r["category"] == "fallback"]

    recall = (
        sum(1 for r in in_scope if r["recall_hit"]) / len(in_scope)
        if in_scope
        else 0.0
    )
    faithfulness = (
        sum(1 for r in in_scope if r["faithful"]) / len(in_scope)
        if in_scope
        else 0.0
    )
    answer_accuracy = (
        sum(1 for r in in_scope if r.get("answer_correct", r["faithful"])) / len(in_scope)
        if in_scope
        else 0.0
    )
    hallucination_rate = (
        sum(1 for r in results if r["hallucinated"]) / total if total else 0.0
    )
    fallback_accuracy = (
        sum(1 for r in fallback_items if r["fallback_ok"]) / len(fallback_items)
        if fallback_items
        else 0.0
    )
    return {
        "total": total,
        "in_scope_total": len(in_scope),
        "fallback_total": len(fallback_items),
        "context_recall": round(recall, 4),
        "faithfulness": round(faithfulness, 4),
        "answer_accuracy": round(answer_accuracy, 4),
        "hallucination_rate": round(hallucination_rate, 4),
        "fallback_accuracy": round(fallback_accuracy, 4),
    }


def evaluate_offline(dataset_path=None, md_path=None, csv_path=None):
    records = load_dataset(dataset_path)
    validate_dataset_no_pii(records)

    md_text = Path(md_path or SOURCE_MD).read_text(encoding="utf-8")
    csv_text = Path(csv_path or SOURCE_CSV).read_text(encoding="utf-8-sig")
    chunks = chunk_markdown(md_text)
    templates, _ = chunk_templates(csv_text)
    store = chunks + templates

    embed_fn = _build_offline_embedder(store)
    for rec, vec in zip(store, embed_fn([r["teks"] for r in store])):
        rec["embedding"] = vec

    class OfflineNoLLM:
        def create(self, **kwargs):
            return [
                SimpleNamespace(
                    choices=[SimpleNamespace(delta=SimpleNamespace(content="__LLM_CALLED__"))]
                )
            ]

    results = []
    for item in records:
        retrieved = search(item["question"], embed_fn, store=store, min_score=0.30)
        if item["category"] == "fallback":
            out = "".join(
                answer(
                    item["question"],
                    embed_fn,
                    client=SimpleNamespace(chat=SimpleNamespace(completions=OfflineNoLLM())),
                    store=store,
                )
            )
            fallback_ok = out == FALLBACK_TEXT
            results.append(
                {
                    "id": item["id"],
                    "category": item["category"],
                    "recall_hit": False,
                    "faithful": fallback_ok,
                    "answer_correct": fallback_ok,
                    "hallucinated": not fallback_ok,
                    "fallback_ok": fallback_ok,
                }
            )
        else:
            hit = _recall_hit(item, retrieved)
            results.append(
                {
                    "id": item["id"],
                    "category": item["category"],
                    "recall_hit": hit,
                    "faithful": hit,
                    "answer_correct": hit,
                    "hallucinated": False,
                    "fallback_ok": True,
                }
            )

    metrics = compute_metrics(results)
    metrics.update(
        {
            "mode": "offline_baseline",
            "note": "Baseline retrieval kata kunci; bukan skor embedding/LLM nyata.",
            "dataset_size": len(records),
            "store_chunks": len(store),
            "pii_violations": 0,
            "live_blocked_reason": (
                None
                if os.environ.get("GROQ_API_KEY") and Path(STORE_PATH).exists()
                else "GROQ_API_KEY dan/atau data/store.json belum tersedia di environment."
            ),
        }
    )
    return metrics


def evaluate_live(dataset_path=None, store_path=None):
    records = load_dataset(dataset_path)
    validate_dataset_no_pii(records)
    store = load_store(store_path or STORE_PATH)
    client = make_client()

    if DEFAULT_VOCAB_PATH.exists():
        embed_fn = load_tfidf_embedder(DEFAULT_VOCAB_PATH)
    else:
        def embed_fn(texts):
            response = client.embeddings.create(model=EMBED_MODEL, input=texts)
            return [item.embedding for item in response.data]

    results = []
    for item in records:
        retrieved = search(item["question"], embed_fn, store=store)
        out = "".join(answer(item["question"], embed_fn, client=client, store=store))
        if item["category"] == "fallback":
            fallback_ok = out == FALLBACK_TEXT
            results.append(
                {
                    "id": item["id"],
                    "category": item["category"],
                    "recall_hit": False,
                    "faithful": fallback_ok,
                    "answer_correct": fallback_ok,
                    "hallucinated": not fallback_ok,
                    "fallback_ok": fallback_ok,
                }
            )
        else:
            hit = _recall_hit(item, retrieved)
            faithful = _is_faithful_to_context(out, retrieved)
            correct = _is_answer_correct(out, item, retrieved)
            results.append(
                {
                    "id": item["id"],
                    "category": item["category"],
                    "recall_hit": hit,
                    "faithful": faithful,
                    "answer_correct": correct,
                    "hallucinated": not faithful,
                    "fallback_ok": True,
                }
            )

    metrics = compute_metrics(results)
    metrics.update(
        {
            "mode": "live_groq",
            "dataset_size": len(records),
            "store_chunks": len(store),
            "pii_violations": 0,
        }
    )
    return metrics


def main():
    parser = argparse.ArgumentParser(description="Evaluasi akurasi dan PII dataset TAK")
    parser.add_argument("--mode", choices=["auto", "offline", "live"], default="auto")
    args = parser.parse_args()

    can_live = bool(os.environ.get("GROQ_API_KEY")) and Path(STORE_PATH).exists()
    if args.mode == "live" or (args.mode == "auto" and can_live):
        summary = evaluate_live()
    else:
        summary = evaluate_offline()
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
