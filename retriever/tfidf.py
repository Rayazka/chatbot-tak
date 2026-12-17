from collections import Counter
import json
import math
from pathlib import Path
import re

DEFAULT_VOCAB_PATH = Path("data/tfidf_vocab.json")


_SYNONYM_MAP = {
    "d3": ["diploma", "3"],
    "d4": ["diploma", "4"],
    "s1": ["sarjana"],
    "pjj": ["pendidikan", "jarak", "jauh"],
    "ext": ["ekstensi"],
    "gimana": ["bagaimana"],
    "gmn": ["bagaimana"],
    "dapet": ["mendapatkan", "memperoleh", "dapat"],
    "dapat": ["mendapatkan", "memperoleh"],
    "ngajuin": ["mengajukan", "pengajuan"],
    "ajuin": ["mengajukan", "pengajuan"],
    "bikin": ["membuat", "mengajukan"],
    "poin": ["nilai", "poin"],
    "minimal": ["minimal", "minimum"],
    "minimum": ["minimal", "minimum"],
    "syarat": ["syarat", "ketentuan"],
    "eror": ["error", "kendala"],
    "error": ["eror", "kendala"],
}


def _stem_id(tok: str) -> str:
    if len(tok) <= 4:
        return tok
    for suf in ("nya", "kan", "an", "i"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 3:
            tok = tok[: -len(suf)]
            break
    for pref in ("meng", "meny", "mem", "men", "me", "peng", "peny", "pem", "pen", "di", "ke", "ber", "ter"):
        if tok.startswith(pref) and len(tok) - len(pref) >= 3:
            tok = tok[len(pref) :]
            break
    return tok


def tokenize(text: str) -> list[str]:
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    expanded = []
    for tok in raw_tokens:
        expanded.append(tok)
        stemmed = _stem_id(tok)
        if stemmed != tok:
            expanded.append(stemmed)
        if tok in _SYNONYM_MAP:
            expanded.extend(_SYNONYM_MAP[tok])
    # Tambahkan bigram untuk menangkap frasa seperti "diploma 3", "tak wajib", "poin minimal"
    for a, b in zip(raw_tokens, raw_tokens[1:]):
        expanded.append(f"{a}_{b}")
    return expanded


def fit_tfidf(texts: list[str]) -> dict:
    doc_freq = Counter()
    for text in texts:
        doc_freq.update(set(tokenize(text)))
    vocab = sorted(doc_freq.keys())
    n_docs = max(len(texts), 1)
    idf = {tok: math.log((n_docs + 1) / (doc_freq[tok] + 1)) + 1.0 for tok in vocab}
    return {"vocab": vocab, "idf": idf}


def transform_tfidf(texts: list[str], model: dict) -> list[list[float]]:
    vocab = model["vocab"]
    idf = model["idf"]
    index = {tok: i for i, tok in enumerate(vocab)}
    vectors = []
    for text in texts:
        vec = [0.0] * len(vocab)
        counts = Counter(tokenize(text))
        for tok, cnt in counts.items():
            if tok in index:
                vec[index[tok]] = cnt * idf[tok]
        vectors.append(vec)
    return vectors


def save_tfidf_model(model: dict, path: Path | str = DEFAULT_VOCAB_PATH) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
    tmp.replace(target)


def load_tfidf_embedder(path: Path | str = DEFAULT_VOCAB_PATH):
    model = json.loads(Path(path).read_text(encoding="utf-8"))

    def embed(texts: list[str]) -> list[list[float]]:
        return transform_tfidf(texts, model)

    return embed
