# Admin Guide

## Sign in

1. Open `/admin`.
2. Enter the admin password.
3. Select **Masuk Admin**.

The admin password is checked against the SHA-256 hash in `ADMIN_PASSWORD_HASH` on the backend. A normal student chat does not need a login.

## Read analytics

After login, the dashboard shows:

- **Total Pertanyaan** — number of recorded questions.
- **Terjawab** — questions that found source chunks.
- **Gagal / Fallback** — questions with no source above the score threshold.
- **Feedback** — count of thumbs up and thumbs down.
- **Top Intent Pertanyaan** — most frequent source section or template category.
- **Pertanyaan Gagal / Fallback** — questions that need a new template or document.

Email addresses, phone numbers, and ticket IDs are masked before logs or feedback are saved.

## Upload a document

1. Select a file in **Unggah Dokumen Pengetahuan**.
2. Supported files: `.md`, `.markdown`, `.txt`, `.csv`, `.pdf`, and `.docx`.
3. Fill **Nama Sumber** (for example `SK TAK 2026`).
4. Fill **Tahun**.
5. Select **Unggah**.

The system extracts text, splits it into chunks, creates embeddings, and adds the chunks to the active store. The result shows how many chunks were added and how many failed.

- For `.md`, headings `#`, `##`, and `###` become the source section.
- For `.docx`, Heading styles become markdown headings, and tables are kept as markdown rows.
- For `.pdf`, text is extracted page by page. Scanned image-only PDFs need OCR first.
- For `.csv`, the file must use `;` as delimiter and the TemplateAI format.

Maximum upload size is 2 MB.

## Deactivate and restore a document

- Select **Nonaktifkan** on an active document. Search will stop using its chunks immediately.
- Select **Aktifkan** on an inactive document. Search will use it again.

Changes are saved to `DATA_DIR/store.json` and survive a restart.

## Practice for admins

- Check the source document before you upload it.
- Use a clear year in **Tahun** so old rules are easy to find.
- If many questions fail, add a template or correct the source document.
- Read failed questions often. They show gaps in the knowledge base.

## Student fallback contacts

When the bot has no source, it tells the student to use:

- SITU TAK: https://situ-kem.telkomuniversity.ac.id/tak
- Student Affairs / Service Desk PuTI
