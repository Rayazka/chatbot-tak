import json
import math
from pathlib import Path

from config.settings import MIN_SCORE, STORE_PATH, TOP_K


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


def load_store(path=None):
    return json.loads(Path(path or STORE_PATH).read_text(encoding="utf-8"))


def save_store(records, path=None):
    target = Path(path or STORE_PATH)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.tmp")
    tmp.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    tmp.replace(target)


def search(question, embed_fn, store=None, top_k=TOP_K, min_score=MIN_SCORE):
    records = store if store is not None else load_store()
    query_vector = embed_fn([question])[0]
    scored = []
    for record in records:
        if not record["metadata"].get("status_aktif", True):
            continue
        score = cosine(query_vector, record["embedding"])
        if score >= min_score:
            scored.append({**record, "skor": round(score, 4)})
    scored.sort(
        key=lambda r: (
            0 if r.get("metadata", {}).get("sumber") == "SK TAK 2025" else 1,
            -r["skor"],
        )
    )
    return scored[:top_k]
