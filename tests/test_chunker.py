from ingestion.chunker import chunk_markdown, chunk_templates


def test_chunk_markdown_keeps_heading():
    md = "# Judul\n\n## Pasal 4\nNilai minimal 60.\n\n### Lampiran II\nTabel syarat.\n"
    chunks = chunk_markdown(md)
    assert len(chunks) == 2
    assert chunks[0]["metadata"]["bagian"] == "Pasal 4"
    assert chunks[0]["metadata"]["sumber"] == "SK TAK 2025"
    assert "Nilai minimal 60" in chunks[0]["teks"]
    assert chunks[1]["metadata"]["bagian"] == "Lampiran II"


def test_chunk_templates_skips_header_and_empty():
    text = (
        "No.;Kategori Kendala Paling Umum;Template Balasan (Siap Digunakan)\n"
        "1;SKPI;Balasan A\n"
        "2;Terpenuhi;\n"
    )
    records, skipped = chunk_templates(text)
    assert len(records) == 1
    assert skipped == 1
    assert "Balasan A" in records[0]["teks"]
    assert records[0]["metadata"]["jenis"] == "template"


def test_chunk_markdown_splits_long_section_with_overlap():
    md = "## Pasal 4\n" + ("baris syarat\n" * 400)
    chunks = chunk_markdown(md)
    assert len(chunks) > 1
    assert all(c["metadata"]["bagian"] == "Pasal 4" for c in chunks)
    assert chunks[0]["teks"].startswith("Pasal 4")
