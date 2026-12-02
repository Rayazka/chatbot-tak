import csv
import io
import re

MAX_CHARS = 2400
OVERLAP_CHARS = 400


def _split_body(body):
    if len(body) <= MAX_CHARS:
        return [body]
    lines = body.splitlines(keepends=True)
    header = next((line.rstrip("\n") for line in lines if "|" in line), "")
    parts, current, length = [], [], 0
    for line in lines:
        if current and length + len(line) > MAX_CHARS:
            text = "".join(current)
            parts.append(text)
            overlap = text[-OVERLAP_CHARS:]
            current = [f"{header}\n{overlap}"] if header else [overlap]
            length = len(current[0])
        current.append(line)
        length += len(line)
    if current:
        parts.append("".join(current))
    return parts


def chunk_markdown(text, source="SK TAK 2025"):
    chunks, heading, buf = [], "", []

    def flush():
        body = "\n".join(buf).strip()
        for part in _split_body(body) if body else []:
            chunks.append({
                "id": f"sk-{len(chunks) + 1:04d}",
                "teks": f"{heading}\n{part}" if heading else part,
                "metadata": {
                    "jenis": "sk_tak",
                    "sumber": source,
                    "bagian": heading,
                    "tahun_berlaku": 2025,
                    "status_aktif": True,
                },
            })

    for line in text.splitlines():
        match = re.match(r"^(#{1,3})\s+(.*)$", line)
        if match:
            flush()
            buf = []
            heading = match.group(2).strip()
        else:
            buf.append(line)
    flush()
    return chunks


def chunk_templates(text):
    records, skipped = [], 0
    for row in csv.reader(io.StringIO(text), delimiter=";"):
        if len(row) < 3:
            continue
        kategori, template = row[1].strip(), row[2].strip()
        if kategori == "Kategori Kendala Paling Umum":
            continue
        if not kategori or not template:
            skipped += 1
            continue
        records.append({
            "id": f"tpl-{len(records) + 1:04d}",
            "teks": f"Kategori: {kategori}\nBalasan: {template}",
            "metadata": {
                "jenis": "template",
                "sumber": "TemplateAI.csv",
                "bagian": kategori,
                "tahun_berlaku": 2025,
                "status_aktif": True,
            },
        })
    return records, skipped
