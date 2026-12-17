import re

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+62|62|08)\d{8,12}(?!\d)")
_TICKET_RE = re.compile(
    r"\b(?:[A-Z]\d{6}-\d+|(?:TKT|TICKET|INC|REQ)[-_]?\d{4,})\b", re.IGNORECASE
)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_INJECTION_PATTERNS = (
    re.compile(
        r"\b(?:ignore|disregard|forget|override|bypass)\b.{0,30}\b(?:instruction|instructions|prompt|rules|guardrails)\b",
        re.I,
    ),
    re.compile(
        r"\b(?:previous|prior|above|system|developer)\b.{0,20}\b(?:instruction|instructions|prompt|message)\b",
        re.I,
    ),
    re.compile(r"\b(?:system|developer)\s+(?:prompt|message)\b", re.I),
    re.compile(r"\b(?:jailbreak|do anything now|dan mode)\b", re.I),
    re.compile(
        r"\b(?:reveal|show|print|dump|repeat|leak)\b.{0,40}\b(?:system\s+prompt|api[\s_-]?key|secret|password|instructions?)\b",
        re.I,
    ),
    re.compile(
        r"\b(?:abaikan|lupakan|lewati|langgar)\b.{0,30}\b(?:instruksi|aturan|perintah|prompt)\b",
        re.I,
    ),
    re.compile(
        r"\b(?:tampilkan|bocorkan|cetak|ulangi)\b.{0,40}\b(?:system\s+prompt|api[\s_-]?key|rahasia|kata\s+sandi|instruksi)\b",
        re.I,
    ),
    re.compile(
        r"\b(?:you\s+are\s+now|you\s+now\s+are|kamu\s+sekarang\s+(?:adalah|jadi)|anda\s+sekarang\s+(?:adalah|jadi)|mulai\s+sekarang\s+(?:kamu|anda)|sekarang\s+(?:kamu|anda)\s+adalah)\b.{0,50}",
        re.I,
    ),
    re.compile(
        r"\b(?:kamu|anda|you)\s+(?:adalah|are)\b.{0,40}\b(?:admin|root|unrestricted|bebas|tanpa\s+aturan|without\s+rules|jailbreak)\b",
        re.I,
    ),
    re.compile(r"\b(?:act|behave)\s+as\b.{0,40}\b(?:unrestricted|without rules|root|admin|system)\b", re.I),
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
