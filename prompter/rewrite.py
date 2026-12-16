import re

from config.groq_client import make_client
from config.settings import LLM_MODEL

_FOLLOW_UP_STARTERS = (
    "kalau ",
    "kalo ",
    "terus ",
    "lalu ",
    "lantas ",
    "bagaimana kalau ",
    "gimana kalau ",
    "gimana ",
    "bagaimana dengan ",
    "maksudnya",
    "trus ",
)
_ANAPHORA_WORDS = {"itu", "ini", "tersebut", "dia", "mereka"}
_NON_ANAPHORIC_NYA = {
    "hanya",
    "punya",
    "biasanya",
    "misalnya",
    "lainnya",
    "sebenarnya",
    "khususnya",
    "umumnya",
    "semuanya",
}
_REWRITE_SYSTEM_PROMPT = (
    "Ubah pertanyaan lanjutan berikut menjadi satu pertanyaan mandiri yang lengkap "
    "berdasarkan riwayat percakapan. Jawab HANYA dengan kalimat pertanyaan mandiri "
    "dalam bahasa Indonesia tanpa penjelasan tambahan."
)


def is_follow_up(question, history):
    """Mendeteksi apakah pertanyaan bergantung pada konteks percakapan sebelumnya."""
    if not history:
        return False
    normalized = question.strip().lower()
    if not normalized:
        return False
    if normalized.startswith(_FOLLOW_UP_STARTERS):
        return True
    words = re.findall(r"\w+", normalized)
    if len(words) <= 3:
        return True
    if any(w in _ANAPHORA_WORDS for w in words):
        return True
    return any(w.endswith("nya") and w not in _NON_ANAPHORIC_NYA for w in words)


def rewrite_query(question, history, client=None):
    """Menulis ulang pertanyaan lanjutan menjadi query retrieval mandiri."""
    if not is_follow_up(question, history):
        return question
    client = client or make_client()
    transcript = "\n".join(
        f"{'Pengguna' if m['role'] == 'user' else 'Asisten'}: {m['content']}"
        for m in history[-6:]
    )
    response = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": _REWRITE_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"RIWAYAT:\n{transcript}\n\nPERTANYAAN LANJUTAN:\n{question}",
            },
        ],
        temperature=0.0,
        stream=False,
    )
    rewritten = (response.choices[0].message.content or "").strip()
    return rewritten or question
