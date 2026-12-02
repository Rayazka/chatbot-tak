import json

from ingestion.build_store import build_store


def test_build_store_writes_records(tmp_path):
    md = tmp_path / "doc.md"
    md.write_text("## Pasal 4\nNilai 60.", encoding="utf-8")
    csvp = tmp_path / "t.csv"
    csvp.write_text(
        "No.;Kategori Kendala Paling Umum;Template Balasan (Siap Digunakan)\n"
        "1;SKPI;Balasan A\n",
        encoding="utf-8",
    )
    out = tmp_path / "store.json"

    stats = build_store(
        embed_fn=lambda texts: [[float(i)] for i in range(len(texts))],
        md_path=md,
        csv_path=csvp,
        out_path=out,
    )
    data = json.loads(out.read_text(encoding="utf-8"))

    assert stats == {"total": 2, "sk_tak": 1, "template": 1, "skipped": 0, "errors": 0}
    assert all("embedding" in r and "sumber" in r["metadata"] for r in data)
    assert "@" not in out.read_text(encoding="utf-8")


def test_build_store_skips_failed_embedding(tmp_path):
    md = tmp_path / "doc.md"
    md.write_text("## Pasal 4\nNilai 60.", encoding="utf-8")
    csvp = tmp_path / "t.csv"
    csvp.write_text(
        "No.;Kategori Kendala Paling Umum;Template Balasan (Siap Digunakan)\n"
        "1;SKPI;Balasan A\n",
        encoding="utf-8",
    )
    out = tmp_path / "store.json"

    def flaky(texts):
        return [None if "Pasal" in t else [1.0] for t in texts]

    stats = build_store(embed_fn=flaky, md_path=md, csv_path=csvp, out_path=out)
    data = json.loads(out.read_text(encoding="utf-8"))

    assert stats["errors"] == 1
    assert stats["total"] == 1
    assert [r["metadata"]["jenis"] for r in data] == ["template"]
