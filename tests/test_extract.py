from io import BytesIO

from docx import Document

from ingestion.extract import extract_text


def _minimal_pdf(text):
    def esc(value):
        return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    stream = f"BT /F1 12 Tf 72 720 Td ({esc(text)}) Tj ET".encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{number} 0 obj\n".encode())
        out.extend(body)
        out.extend(b"\nendobj\n")
    xref_at = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode())
    out.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        out.extend(f"{offset:010d} 00000 n \n".encode())
    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    )
    return bytes(out)


def test_extract_pdf_text():
    text, is_template = extract_text(".pdf", _minimal_pdf("Nilai minimal TAK 60"))
    assert is_template is False
    assert "Nilai minimal TAK 60" in text


def test_extract_docx_keeps_heading_and_table():
    document = Document()
    document.add_heading("Pasal 4", level=2)
    document.add_paragraph("Nilai minimal TAK 60.")
    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Jenjang"
    table.cell(0, 1).text = "Minimal"
    table.cell(1, 0).text = "Sarjana"
    table.cell(1, 1).text = "60"
    buffer = BytesIO()
    document.save(buffer)

    text, is_template = extract_text(".docx", buffer.getvalue())
    assert is_template is False
    assert "## Pasal 4" in text
    assert "Nilai minimal TAK 60." in text
    assert "| Sarjana | 60 |" in text
