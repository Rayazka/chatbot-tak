FALLBACK_TEXT = (
    "Maaf, informasi ini belum tersedia di dokumen layanan TAK. "
    "Silakan cek SITU TAK (https://situ-kem.telkomuniversity.ac.id/tak) "
    "atau hubungi Student Affairs / Service Desk PuTI."
)

SYSTEM_PROMPT = (
    "Kamu asisten layanan TAK Telkom University. Jawab HANYA berdasarkan KONTEKS. "
    "Untuk aturan, nilai, pasal, atau syarat, utamakan sumber SK TAK 2025; "
    "untuk cara, verifikasi, error, atau prosedur internal, utamakan TemplateAI.csv. "
    "Sertakan sitasi [Sumber: ..., bagian: ...] di akhir jawaban. "
    "Jangan mengarang informasi di luar konteks."
)


def build_prompt(question, chunks):
    if not chunks:
        return None
    context = "\n\n".join(
        f"[{i + 1}] {c['teks']}\n"
        f"(Sumber: {c['metadata']['sumber']}, {c['metadata']['bagian']})"
        for i, c in enumerate(chunks)
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"KONTEKS:\n{context}\n\nPERTANYAAN:\n{question}"},
    ]
