FALLBACK_TEXT = (
    "Maaf, informasi ini belum tersedia di dokumen layanan TAK. "
    "Silakan cek SITU TAK (https://situ-kem.telkomuniversity.ac.id/tak) "
    "atau hubungi Student Affairs / Service Desk PuTI."
)

SYSTEM_PROMPT = (
    "Kamu asisten layanan TAK Telkom University. Jawab HANYA berdasarkan KONTEKS. "
    "Prioritaskan merujuk ke dokumen SK TAK 2025 terlebih dahulu; hanya gunakan dokumen lain "
    "(seperti TemplateAI.csv) apabila tidak ditemukan jawaban yang cocok di SK TAK 2025. "
    "Sertakan sitasi [Sumber: ..., bagian: ...] di akhir jawaban. "
    "Jangan mengarang informasi di luar konteks."
)


def build_prompt(question, chunks, history=None):
    if not chunks:
        return None
    context = "\n\n".join(
        f"[{i + 1}] {c['teks']}\n"
        f"(Sumber: {c['metadata']['sumber']}, {c['metadata']['bagian']})"
        for i, c in enumerate(chunks)
    )
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(
            {"role": m["role"], "content": m["content"]}
            for m in history
        )
    messages.append(
        {"role": "user", "content": f"KONTEKS:\n{context}\n\nPERTANYAAN:\n{question}"}
    )
    return messages
