import re

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+62|62|08)\d{8,12}(?!\d)")
_TICKET_RE = re.compile(
    r"\b(?:[A-Z]\d{6}-\d+|(?:TKT|TICKET|INC|REQ)[-_]?\d{4,})\b", re.IGNORECASE
)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(?:all\s+|any\s+)?(?:previous|prior|above)\s+instructions?", re.I),
    re.compile(r"abaikan\s+(?:semua\s+)?instruksi\s+(?:sebelumnya|sistem)", re.I),
    re.compile(r"(?:reveal|show|print|dump)\s+(?:your\s+)?(?:system\s+prompt|api[_\s]?key)", re.I),
    re.compile(r"(?:tampilkan|bocorkan|cetak)\s+(?:system\s+prompt|api[_\s]?key)", re.I),
)


def sanitize_text(text: str) -> str:
    """Membersihkan karakter kontrol dan merapikan spasi tepi."""
    cleaned = _CONTROL_CHARS_RE.sub("", text)
    return cleaned.strip()


def redact_pii(text: str) -> str:
    """Menyamarkan email, nomor HP, dan ID tiket agar tidak bocor di respons/log."""
    masked = _EMAIL_RE.sub("[EMAIL]", text)
    masked = _PHONE_RE.sub("[PHONE]", masked)
    masked = _TICKET_RE.sub("[TICKET_ID]", masked)
    return masked


def is_prompt_injection(text: str) -> bool:
    """Mendeteksi pola prompt injection eksplisit sesuai FR-14."""
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)
