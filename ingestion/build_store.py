import json
import os
from pathlib import Path

from config.groq_client import make_client
from config.settings import EMBED_MODEL, SOURCE_CSV, SOURCE_MD, STORE_PATH
from ingestion.chunker import chunk_markdown, chunk_templates
from retriever.tfidf import fit_tfidf, save_tfidf_model, transform_tfidf


def embed_with_groq(texts, client=None):
    client = client or make_client()
    vectors = []
    for start in range(0, len(texts), 16):
        batch = texts[start:start + 16]
        response = client.embeddings.create(model=EMBED_MODEL, input=batch)
        vectors.extend(item.embedding for item in response.data)
    return vectors


def build_store(embed_fn=None, md_path=None, csv_path=None, out_path=None):
    md_path = Path(md_path or SOURCE_MD)
    csv_path = Path(csv_path or SOURCE_CSV)
    out_path = Path(out_path or STORE_PATH)

    chunks = chunk_markdown(md_path.read_text(encoding="utf-8"))
    templates, skipped = chunk_templates(csv_path.read_text(encoding="utf-8-sig"))
    records = chunks + templates

    if embed_fn is None:
        if os.environ.get("EMBED_PROVIDER", "tfidf").lower() == "groq":
            embed_fn = embed_with_groq
        else:
            model = fit_tfidf([r["teks"] for r in records])
            save_tfidf_model(model, out_path.parent / "tfidf_vocab.json")
            embed_fn = lambda texts: transform_tfidf(texts, model)

    errors = 0
    for record, vector in zip(records, embed_fn([r["teks"] for r in records])):
        if vector is None:
            errors += 1
            continue
        record["embedding"] = vector
    records = [r for r in records if "embedding" in r]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out_path)
    return {
        "total": len(records),
        "sk_tak": len(chunks) - errors,
        "template": len(templates),
        "skipped": skipped,
        "errors": errors,
    }


if __name__ == "__main__":
    print(build_store())
