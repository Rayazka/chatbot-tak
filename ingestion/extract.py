from io import BytesIO
from pathlib import Path


class DocumentExtractionError(ValueError):
    pass


def _extract_pdf(raw_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover - depends on deployment image
        raise DocumentExtractionError("Parser PDF belum terpasang.") from exc
    try:
        reader = PdfReader(BytesIO(raw_bytes))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages).strip()
    except Exception as exc:
        raise DocumentExtractionError("File PDF tidak dapat dibaca.") from exc


def _extract_docx(raw_bytes: bytes) -> str:
    try:
        from docx import Document
    except ImportError as exc:  # pragma: no cover - depends on deployment image
        raise DocumentExtractionError("Parser DOCX belum terpasang.") from exc
    try:
        document = Document(BytesIO(raw_bytes))
    except Exception as exc:
        raise DocumentExtractionError("File DOCX tidak dapat dibaca.") from exc

    parts = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style = (paragraph.style.name or "").lower() if paragraph.style else ""
        if style.startswith("heading"):
            level = 2
            for digit in ("1", "2", "3"):
                if digit in style:
                    level = int(digit)
                    break
            parts.append(f"{'#' * level} {text}")
        else:
            parts.append(text)

    for table in document.tables:
        rows = []
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            rows.append("| " + " | ".join(cells) + " |")
        if rows:
            parts.append("\n".join(rows))
    return "\n\n".join(parts).strip()


def extract_text(ext: str, raw_bytes: bytes) -> tuple[str, bool]:
    """Kembalikan (teks, is_template). Raise DocumentExtractionError bila gagal."""
    ext = ext.lower()
    if ext == ".csv":
        try:
            return raw_bytes.decode("utf-8-sig"), True
        except UnicodeDecodeError as exc:
            raise DocumentExtractionError("File CSV harus memakai encoding UTF-8.") from exc
    if ext in {".md", ".markdown", ".txt"}:
        try:
            return raw_bytes.decode("utf-8-sig"), False
        except UnicodeDecodeError as exc:
            raise DocumentExtractionError("File teks harus memakai encoding UTF-8.") from exc
    if ext == ".pdf":
        return _extract_pdf(raw_bytes), False
    if ext == ".docx":
        return _extract_docx(raw_bytes), False
    raise DocumentExtractionError(f"Format file '{Path(ext).suffix or 'unknown'}' belum didukung.")
