"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import {
  AdminAuthError,
  AdminSession,
  DocumentSummary,
  LogsAnalytics,
  activateDocument,
  deactivateDocument,
  fetchDocuments,
  fetchLogsAnalytics,
  isAdminSessionValid,
  loginAdmin,
  uploadDocument,
} from "../lib/admin-client";

const SESSION_STORAGE_KEY = "tak_admin_session";

export function AdminDashboard() {
  const [session, setSession] = useState<AdminSession | null>(null);
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [isLoggingIn, setIsLoggingIn] = useState(false);

  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [analytics, setAnalytics] = useState<LogsAnalytics | null>(null);
  const [isLoadingData, setIsLoadingData] = useState(false);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [sumber, setSumber] = useState("");
  const [tahunBerlaku, setTahunBerlaku] = useState("2025");
  const [isUploading, setIsUploading] = useState(false);
  const [updatingId, setUpdatingId] = useState<string | null>(null);

  async function loadDashboardData(accessToken: string) {
    const [docs, logs] = await Promise.all([
      fetchDocuments(accessToken),
      fetchLogsAnalytics(accessToken, 5),
    ]);
    setDocuments(docs);
    setAnalytics(logs);
  }

  useEffect(() => {
    let cancelled = false;

    async function restoreSession() {
      try {
        const raw = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
        if (!raw) return;
        const parsed = JSON.parse(raw) as AdminSession;
        if (!isAdminSessionValid(parsed)) {
          window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
          return;
        }
        const [docs, logs] = await Promise.all([
          fetchDocuments(parsed.accessToken),
          fetchLogsAnalytics(parsed.accessToken, 5),
        ]);
        if (!cancelled) {
          setSession(parsed);
          setDocuments(docs);
          setAnalytics(logs);
        }
      } catch {
        window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
      }
    }

    void restoreSession();
    return () => {
      cancelled = true;
    };
  }, []);

  function clearSession(reason?: string) {
    window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
    setSession(null);
    setDocuments([]);
    setAnalytics(null);
    if (reason) {
      setAuthError(reason);
    }
  }

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    if (!password.trim() || isLoggingIn) return;

    setAuthError(null);
    setIsLoggingIn(true);
    try {
      const nextSession = await loginAdmin(password);
      window.sessionStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(nextSession));
      setSession(nextSession);
      setPassword("");
      await loadDashboardData(nextSession.accessToken);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Gagal masuk sebagai admin.";
      setAuthError(msg);
    } finally {
      setIsLoggingIn(false);
    }
  }

  async function handleRefresh() {
    if (!isAdminSessionValid(session) || !session) return;
    setActionError(null);
    setIsLoadingData(true);
    try {
      await loadDashboardData(session.accessToken);
    } catch (err) {
      if (err instanceof AdminAuthError) {
        clearSession(err.message);
        return;
      }
      setActionError(err instanceof Error ? err.message : "Gagal memuat ulang data.");
    } finally {
      setIsLoadingData(false);
    }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!isAdminSessionValid(session) || !session || !selectedFile || isUploading) return;

    setActionMessage(null);
    setActionError(null);
    setIsUploading(true);
    try {
      const result = await uploadDocument(session.accessToken, {
        file: selectedFile,
        sumber,
        tahunBerlaku: Number(tahunBerlaku) || 2025,
      });
      setActionMessage(
        `Dokumen "${result.sumber}" berhasil diunggah (${result.chunks_added} chunk ditambahkan).`
      );
      setSelectedFile(null);
      setSumber("");
      await loadDashboardData(session.accessToken);
    } catch (err) {
      if (err instanceof AdminAuthError) {
        clearSession(err.message);
        return;
      }
      setActionError(err instanceof Error ? err.message : "Gagal mengunggah dokumen.");
    } finally {
      setIsUploading(false);
    }
  }

  async function handleStatusChange(docId: string, active: boolean) {
    if (!isAdminSessionValid(session) || !session || updatingId) return;

    setActionMessage(null);
    setActionError(null);
    setUpdatingId(docId);
    try {
      const result = active
        ? await activateDocument(session.accessToken, docId)
        : await deactivateDocument(session.accessToken, docId);
      setActionMessage(
        active
          ? `Dokumen "${result.doc_id}" diaktifkan kembali (${result.chunks_updated} chunk diperbarui).`
          : `Dokumen "${result.doc_id}" dinonaktifkan (${result.chunks_updated} chunk diperbarui).`
      );
      await loadDashboardData(session.accessToken);
    } catch (err) {
      if (err instanceof AdminAuthError) {
        clearSession(err.message);
        return;
      }
      setActionError(
        err instanceof Error ? err.message : "Gagal mengubah status dokumen."
      );
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <div className="flex min-h-dvh flex-col bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-10 border-b border-red-900/20 bg-[#B6252A] text-white shadow-xs">
        <div className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div>
            <p className="text-xs font-medium tracking-wide uppercase text-red-100">
              Kemahasiswaan Telkom University
            </p>
            <h1 className="text-lg font-bold tracking-tight sm:text-xl">
              Dashboard Admin Layanan TAK
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/"
              className="rounded-lg border border-white/30 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              Chat Mahasiswa
            </Link>
            {isAdminSessionValid(session) && (
              <button
                type="button"
                onClick={() => clearSession()}
                className="min-h-[38px] rounded-lg bg-white px-3 py-2 text-xs font-semibold text-[#9B1C20] transition-colors hover:bg-red-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
              >
                Keluar
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6">
        {!isAdminSessionValid(session) ? (
          <section
            aria-label="Login Admin"
            className="mx-auto my-auto w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8"
          >
            <span className="inline-block rounded-full bg-red-50 px-3 py-1 text-xs font-semibold text-[#9B1C20]">
              Akses Terbatas (Admin)
            </span>
            <h2 className="mt-3 text-xl font-bold text-slate-900">
              Masuk ke Dashboard Admin
            </h2>
            <p className="mt-1.5 text-sm text-slate-600">
              Hanya staf admin Kemahasiswaan yang dapat mengelola dokumen SK TAK dan melihat
              analitik pertanyaan anonim.
            </p>

            <form onSubmit={(e) => void handleLogin(e)} className="mt-5 space-y-4">
              <div>
                <label
                  htmlFor="admin-password"
                  className="block text-sm font-medium text-slate-800"
                >
                  Kata Sandi Admin
                </label>
                <input
                  id="admin-password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Masukkan kata sandi admin"
                  className="mt-1.5 min-h-[44px] w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-[#B6252A] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A]"
                />
              </div>

              {authError && (
                <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs font-medium text-red-800">
                  {authError}
                </p>
              )}

              <button
                type="submit"
                disabled={isLoggingIn || !password.trim()}
                className="min-h-[44px] w-full rounded-xl bg-[#B6252A] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#8E1A1E] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] disabled:bg-slate-300 disabled:text-slate-600"
              >
                {isLoggingIn ? "Memverifikasi..." : "Masuk Admin"}
              </button>
            </form>
          </section>
        ) : (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">
                  Ringkasan &amp; Kelola Pengetahuan TAK
                </h2>
                <p className="text-sm text-slate-600">
                  Seluruh log pertanyaan dan feedback ditampilkan secara anonim tanpa PII.
                </p>
              </div>
              <button
                type="button"
                onClick={() => void handleRefresh()}
                disabled={isLoadingData}
                className="min-h-[40px] rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-800 hover:border-slate-400 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A]"
              >
                {isLoadingData ? "Memuat..." : "Muat Ulang Data"}
              </button>
            </div>

            {actionMessage && (
              <p
                role="status"
                className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-900"
              >
                {actionMessage}
              </p>
            )}
            {actionError && (
              <p
                role="alert"
                className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm font-medium text-red-900"
              >
                {actionError}
              </p>
            )}

            {/* Analitik KPI Cards */}
            {analytics && (
              <section aria-label="Ringkasan Analitik" className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                  <p className="text-xs font-medium text-slate-600">Total Pertanyaan</p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">
                    {analytics.total_queries}
                  </p>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                  <p className="text-xs font-medium text-slate-600">Terjawab</p>
                  <p className="mt-1 text-2xl font-bold text-emerald-700">
                    {analytics.answered_count}
                  </p>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                  <p className="text-xs font-medium text-slate-600">Gagal / Fallback</p>
                  <p className="mt-1 text-2xl font-bold text-[#B6252A]">
                    {analytics.failed_count}
                  </p>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
                  <p className="text-xs font-medium text-slate-600">Feedback (👍 / 👎)</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {analytics.feedback_summary.up} / {analytics.feedback_summary.down}
                  </p>
                </div>
              </section>
            )}

            {/* Unggah Dokumen */}
            <section
              aria-label="Unggah Dokumen Baru"
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <h3 className="text-base font-bold text-slate-900">
                Unggah Dokumen Pengetahuan (.md, .txt, .csv, .pdf, .docx)
              </h3>
              <form
                onSubmit={(e) => void handleUpload(e)}
                className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-4 sm:items-end"
              >
                <div className="sm:col-span-2">
                  <label htmlFor="doc-file" className="block text-xs font-semibold text-slate-700">
                    File Dokumen
                  </label>
                  <input
                    id="doc-file"
                    type="file"
                    accept=".md,.markdown,.txt,.csv,.pdf,.docx"
                    required
                    onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    className="mt-1 block w-full rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-800 file:mr-3 file:rounded-lg file:border-0 file:bg-[#B6252A] file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A]"
                  />
                </div>
                <div>
                  <label htmlFor="doc-sumber" className="block text-xs font-semibold text-slate-700">
                    Nama Sumber
                  </label>
                  <input
                    id="doc-sumber"
                    type="text"
                    value={sumber}
                    onChange={(e) => setSumber(e.target.value)}
                    placeholder="Mis. SK TAK 2025"
                    className="mt-1 min-h-[40px] w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#B6252A] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A]"
                  />
                </div>
                <div className="flex gap-2">
                  <div className="w-24">
                    <label
                      htmlFor="doc-tahun"
                      className="block text-xs font-semibold text-slate-700"
                    >
                      Tahun
                    </label>
                    <input
                      id="doc-tahun"
                      type="number"
                      min={2000}
                      max={2100}
                      value={tahunBerlaku}
                      onChange={(e) => setTahunBerlaku(e.target.value)}
                      className="mt-1 min-h-[40px] w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-[#B6252A] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A]"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={isUploading || !selectedFile}
                    className="mt-auto min-h-[40px] flex-1 rounded-xl bg-[#B6252A] px-4 py-2 text-xs font-semibold text-white hover:bg-[#8E1A1E] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] disabled:bg-slate-300 disabled:text-slate-600"
                  >
                    {isUploading ? "Mengunggah..." : "Unggah"}
                  </button>
                </div>
              </form>
            </section>

            {/* Daftar Dokumen */}
            <section
              aria-label="Daftar Dokumen"
              className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
            >
              <h3 className="text-base font-bold text-slate-900">Daftar Dokumen Terindeks</h3>
              {documents.length === 0 ? (
                <p className="mt-3 text-sm text-slate-600">Belum ada dokumen di vector store.</p>
              ) : (
                <div className="mt-3 overflow-x-auto">
                  <table className="min-w-full border-collapse text-left text-sm">
                    <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-600">
                      <tr>
                        <th className="px-3 py-2.5">Sumber</th>
                        <th className="px-3 py-2.5">Jenis</th>
                        <th className="px-3 py-2.5">Tahun</th>
                        <th className="px-3 py-2.5">Chunk</th>
                        <th className="px-3 py-2.5">Status</th>
                        <th className="px-3 py-2.5">Aksi</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200">
                      {documents.map((doc) => (
                        <tr key={doc.doc_id}>
                          <td className="px-3 py-2.5 font-medium text-slate-900">
                            {doc.sumber}
                            <span className="block text-xs font-normal text-slate-500">
                              {doc.doc_id}
                            </span>
                          </td>
                          <td className="px-3 py-2.5 text-slate-700">{doc.jenis}</td>
                          <td className="px-3 py-2.5 text-slate-700">{doc.tahun_berlaku}</td>
                          <td className="px-3 py-2.5 text-slate-700">{doc.chunk_count}</td>
                          <td className="px-3 py-2.5">
                            <span
                              className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                                doc.status_aktif
                                  ? "bg-emerald-100 text-emerald-800"
                                  : "bg-slate-200 text-slate-700"
                              }`}
                            >
                              {doc.status_aktif ? "Aktif" : "Nonaktif"}
                            </span>
                          </td>
                          <td className="px-3 py-2.5">
                            <button
                              type="button"
                              disabled={updatingId === doc.doc_id}
                              onClick={() =>
                                void handleStatusChange(doc.doc_id, !doc.status_aktif)
                              }
                              className={`min-h-[36px] rounded-lg border px-3 py-1 text-xs font-semibold focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] disabled:cursor-not-allowed disabled:opacity-50 ${
                                doc.status_aktif
                                  ? "border-red-300 text-[#9B1C20] hover:bg-red-50"
                                  : "border-emerald-300 text-emerald-800 hover:bg-emerald-50"
                              }`}
                            >
                              {updatingId === doc.doc_id
                                ? "Memproses..."
                                : doc.status_aktif
                                  ? "Nonaktifkan"
                                  : "Aktifkan"}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* Analitik Top Intent & Pertanyaan Gagal */}
            {analytics && (
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <section
                  aria-label="Top Intent"
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
                >
                  <h3 className="text-base font-bold text-slate-900">Top Intent Pertanyaan</h3>
                  {analytics.top_intents.length === 0 ? (
                    <p className="mt-2 text-sm text-slate-600">Belum ada log pertanyaan.</p>
                  ) : (
                    <ul className="mt-3 space-y-2">
                      {analytics.top_intents.map((item) => (
                        <li
                          key={item.intent}
                          className="flex items-center justify-between rounded-xl bg-slate-50 px-3.5 py-2 text-sm"
                        >
                          <span className="font-medium text-slate-800">{item.intent}</span>
                          <span className="rounded-full bg-red-50 px-2.5 py-0.5 text-xs font-semibold text-[#9B1C20]">
                            {item.count}x
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>

                <section
                  aria-label="Pertanyaan Gagal Dijawab"
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs"
                >
                  <h3 className="text-base font-bold text-slate-900">
                    Pertanyaan Gagal / Fallback
                  </h3>
                  {analytics.failed_questions.length === 0 ? (
                    <p className="mt-2 text-sm text-slate-600">
                      Tidak ada pertanyaan yang gagal dijawab.
                    </p>
                  ) : (
                    <ul className="mt-3 space-y-2">
                      {analytics.failed_questions.map((item) => (
                        <li
                          key={item.question}
                          className="flex items-center justify-between gap-2 rounded-xl bg-red-50/70 px-3.5 py-2 text-sm"
                        >
                          <span className="text-slate-800">{item.question}</span>
                          <span className="shrink-0 rounded-full bg-white px-2.5 py-0.5 text-xs font-semibold text-[#9B1C20]">
                            {item.count}x
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </section>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
