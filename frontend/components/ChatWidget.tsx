"use client";

import Link from "next/link";
import React, { useEffect, useRef, useState } from "react";

import { CitationItem, streamChat, submitFeedback } from "../lib/chat-client";
import { QUICK_PROMPTS } from "../lib/quick-prompts";
import { MarkdownContent } from "./MarkdownContent";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: CitationItem[];
  serverMessageId?: string;
  feedback?: "up" | "down";
  feedbackError?: string;
  isError?: boolean;
}

function makeId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID().replace(/-/g, "");
  }
  return `id-${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

export function ChatWidget() {
  const sessionIdRef = useRef<string>("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [statusError, setStatusError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  function getSessionId(): string {
    if (!sessionIdRef.current) {
      sessionIdRef.current = makeId();
    }
    return sessionIdRef.current;
  }

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "auto" });
  }, [messages, isStreaming]);

  async function sendMessage(rawText: string) {
    const trimmed = rawText.trim();
    if (!trimmed || isStreaming) return;
    if (trimmed.length > 1000) {
      setStatusError("Pertanyaan maksimal 1000 karakter.");
      return;
    }

    const activeSessionId = getSessionId();

    setStatusError(null);
    setInput("");

    const userMsg: ChatMessage = {
      id: makeId(),
      role: "user",
      content: trimmed,
    };
    const assistantLocalId = makeId();
    const assistantMsg: ChatMessage = {
      id: assistantLocalId,
      role: "assistant",
      content: "",
      citations: [],
    };

    setMessages((prev) => [...prev, userMsg, assistantMsg]);
    setIsStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat({
        sessionId: activeSessionId,
        message: trimmed,
        signal: controller.signal,
        onToken: (token) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantLocalId ? { ...m, content: m.content + token } : m
            )
          );
        },
        onCitations: (citations) => {
          setMessages((prev) =>
            prev.map((m) => (m.id === assistantLocalId ? { ...m, citations } : m))
          );
        },
        onDone: (meta) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantLocalId ? { ...m, serverMessageId: meta.message_id } : m
            )
          );
        },
      });
    } catch (err) {
      const errorText =
        err instanceof Error ? err.message : "Terjadi kesalahan saat menghubungi layanan.";
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantLocalId
            ? {
                ...m,
                content: m.content || errorText,
                isError: true,
              }
            : m
        )
      );
    } finally {
      abortRef.current = null;
      setIsStreaming(false);
    }
  }

  async function handleFeedback(localId: string, serverMessageId: string, rating: "up" | "down") {
    try {
      await submitFeedback({ sessionId: getSessionId(), messageId: serverMessageId, rating });
      setMessages((prev) =>
        prev.map((m) =>
          m.id === localId ? { ...m, feedback: rating, feedbackError: undefined } : m
        )
      );
    } catch {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === localId ? { ...m, feedbackError: "Gagal menyimpan feedback." } : m
        )
      );
    }
  }

  function handleReset() {
    abortRef.current?.abort();
    setMessages([]);
    sessionIdRef.current = makeId();
    setStatusError(null);
    setIsStreaming(false);
    inputRef.current?.focus();
  }

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendMessage(input);
    }
  }

  return (
    <div className="flex min-h-dvh flex-col bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-10 border-b border-red-900/20 bg-[#B6252A] text-white shadow-xs">
        <div className="mx-auto flex w-full max-w-4xl items-center justify-between gap-3 px-4 py-3.5 sm:px-6">
          <div className="min-w-0">
            <p className="text-xs font-medium tracking-wide uppercase text-red-100">
              Kemahasiswaan Telkom University
            </p>
            <h1 className="truncate text-lg font-bold tracking-tight sm:text-xl">
              Asisten Layanan TAK
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <Link
              href="/admin"
              className="rounded-lg border border-white/30 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              Admin
            </Link>
            <a
              href="https://situ-kem.telkomuniversity.ac.id/tak"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden rounded-lg border border-white/30 px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-white/15 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white sm:inline-flex"
            >
              SITU TAK
            </a>
            <button
              type="button"
              onClick={handleReset}
              className="min-h-[40px] rounded-lg bg-white px-3 py-2 text-xs font-semibold text-[#9B1C20] transition-colors hover:bg-red-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
            >
              Percakapan Baru
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col px-3 py-4 sm:px-6 sm:py-6">
        {messages.length === 0 ? (
          <section
            aria-label="Panduan cepat layanan TAK"
            className="my-auto rounded-2xl border border-slate-200 bg-white p-5 shadow-xs sm:p-8"
          >
            <span className="inline-block rounded-full bg-red-50 px-3 py-1 text-xs font-semibold text-[#9B1C20]">
              SK TAK 2025 &amp; Layanan Resmi
            </span>
            <h2 className="mt-3 text-xl font-bold text-slate-900 sm:text-2xl">
              Ada kendala terkait TAK atau SKPI?
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-700 sm:text-base">
              Tanyakan aturan poin TAK, syarat SKPI, status verifikasi, atau kendala LMS. Setiap
              jawaban menyertakan rujukan dokumen resmi.
            </p>

            <div className="mt-6">
              <p className="text-xs font-semibold tracking-wide uppercase text-slate-600">
                Pertanyaan Populer
              </p>
              <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {QUICK_PROMPTS.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => void sendMessage(item.prompt)}
                    className="flex min-h-[52px] flex-col items-start justify-center rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-left transition-colors hover:border-[#B6252A] hover:bg-red-50/60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A]"
                  >
                    <span className="text-xs font-semibold text-[#9B1C20]">{item.label}</span>
                    <span className="mt-0.5 text-sm text-slate-800">{item.prompt}</span>
                  </button>
                ))}
              </div>
            </div>
          </section>
        ) : (
          <div className="flex flex-1 flex-col gap-4" aria-live="polite">
            {messages.map((msg, idx) => {
              const isUser = msg.role === "user";
              const isActiveLoading =
                !isUser && isStreaming && idx === messages.length - 1 && !msg.content;

              return (
                <article
                  key={msg.id}
                  className={`flex ${isUser ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[92%] rounded-2xl px-4 py-3 sm:max-w-[82%] sm:px-5 sm:py-4 ${
                      isUser
                        ? "bg-[#B6252A] text-white shadow-xs"
                        : msg.isError
                          ? "border border-red-300 bg-red-50 text-red-900"
                          : "border border-slate-200 bg-white text-slate-900 shadow-xs"
                    }`}
                  >
                    {isUser ? (
                      <p className="whitespace-pre-wrap text-[15px] leading-relaxed">
                        {msg.content}
                      </p>
                    ) : isActiveLoading ? (
                      <div
                        role="status"
                        aria-label="Sedang mencari jawaban"
                        className="flex items-center gap-2 py-1 text-sm text-slate-600"
                      >
                        <span className="inline-flex gap-1" aria-hidden="true">
                          <span className="h-2 w-2 rounded-full bg-[#B6252A] animate-pulse motion-reduce:animate-none" />
                          <span className="h-2 w-2 rounded-full bg-[#B6252A] animate-pulse motion-reduce:animate-none" />
                          <span className="h-2 w-2 rounded-full bg-[#B6252A] animate-pulse motion-reduce:animate-none" />
                        </span>
                        <span>Menyusun jawaban dari dokumen TAK...</span>
                      </div>
                    ) : (
                      <>
                        <MarkdownContent content={msg.content} />

                        {msg.citations && msg.citations.length > 0 && (
                          <div className="mt-3 border-t border-slate-100 pt-2.5">
                            <p className="text-[11px] font-semibold tracking-wide uppercase text-slate-600">
                              Sumber Rujukan
                            </p>
                            <ul className="mt-1.5 flex flex-wrap gap-1.5">
                              {msg.citations.map((cit, cIdx) => (
                                <li
                                  key={`${cit.sumber}-${cit.bagian}-${cIdx}`}
                                  className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-xs text-slate-700"
                                >
                                  {cit.sumber}
                                  {cit.bagian ? ` — ${cit.bagian}` : ""}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {msg.serverMessageId && !msg.isError && (
                          <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2.5">
                            <span className="text-xs text-slate-600">
                              Apakah jawaban ini membantu?
                            </span>
                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                aria-label="Jawaban membantu"
                                aria-pressed={msg.feedback === "up"}
                                disabled={Boolean(msg.feedback)}
                                onClick={() =>
                                  void handleFeedback(msg.id, msg.serverMessageId!, "up")
                                }
                                className={`min-h-[36px] min-w-[44px] rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] ${
                                  msg.feedback === "up"
                                    ? "border-emerald-600 bg-emerald-50 text-emerald-800"
                                    : "border-slate-200 bg-white text-slate-700 hover:border-slate-400 disabled:opacity-50"
                                }`}
                              >
                                👍 Membantu
                              </button>
                              <button
                                type="button"
                                aria-label="Jawaban kurang membantu"
                                aria-pressed={msg.feedback === "down"}
                                disabled={Boolean(msg.feedback)}
                                onClick={() =>
                                  void handleFeedback(msg.id, msg.serverMessageId!, "down")
                                }
                                className={`min-h-[36px] min-w-[44px] rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] ${
                                  msg.feedback === "down"
                                    ? "border-red-600 bg-red-50 text-red-800"
                                    : "border-slate-200 bg-white text-slate-700 hover:border-slate-400 disabled:opacity-50"
                                }`}
                              >
                                👎 Kurang
                              </button>
                            </div>
                            {msg.feedback && (
                              <span className="text-xs font-medium text-emerald-700">
                                Terima kasih atas masukan Anda.
                              </span>
                            )}
                            {msg.feedbackError && (
                              <span className="text-xs text-red-700">{msg.feedbackError}</span>
                            )}
                          </div>
                        )}
                      </>
                    )}
                  </div>
                </article>
              );
            })}
            <div ref={endRef} />
          </div>
        )}
      </main>

      <footer className="sticky bottom-0 border-t border-slate-200 bg-white/95 backdrop-blur-xs">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendMessage(input);
          }}
          className="mx-auto w-full max-w-4xl px-3 py-3 sm:px-6"
        >
          {statusError && (
            <p role="alert" className="mb-2 text-xs font-medium text-red-700">
              {statusError}
            </p>
          )}
          <div className="flex items-end gap-2">
            <label htmlFor="tak-chat-input" className="sr-only">
              Tulis pertanyaan seputar TAK
            </label>
            <textarea
              id="tak-chat-input"
              ref={inputRef}
              rows={1}
              value={input}
              maxLength={1000}
              disabled={isStreaming}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Tanyakan seputar poin TAK, SKPI, atau verifikasi..."
              className="min-h-[44px] max-h-32 flex-1 resize-y rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:border-[#B6252A] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] disabled:bg-slate-100 sm:text-base"
            />
            <button
              type="submit"
              disabled={isStreaming || !input.trim()}
              className="min-h-[44px] shrink-0 rounded-xl bg-[#B6252A] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#8E1A1E] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B6252A] disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600 sm:px-5"
            >
              {isStreaming ? "Mengirim..." : "Kirim"}
            </button>
          </div>
          <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
            <span>Enter untuk kirim, Shift+Enter untuk baris baru</span>
            <span>{input.length}/1000</span>
          </div>
        </form>
      </footer>
    </div>
  );
}
