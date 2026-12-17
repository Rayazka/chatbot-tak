export interface AdminSession {
  accessToken: string;
  role: string;
}

export interface DocumentSummary {
  doc_id: string;
  sumber: string;
  jenis: string;
  tahun_berlaku: number;
  status_aktif: boolean;
  chunk_count: number;
}

export interface DocumentUploadResult {
  doc_id: string;
  sumber: string;
  tahun_berlaku: number;
  status_aktif: boolean;
  chunks_added: number;
  errors: number;
}

export interface DocumentDeactivateResult {
  doc_id: string;
  status_aktif: boolean;
  chunks_updated: number;
}

export interface LogsAnalytics {
  total_queries: number;
  answered_count: number;
  failed_count: number;
  top_intents: Array<{ intent: string; count: number }>;
  top_questions: Array<{ question: string; count: number }>;
  failed_questions: Array<{ question: string; count: number }>;
  feedback_summary: { total: number; up: number; down: number };
  recent_logs: Array<{
    id: string;
    question: string;
    intent: string;
    status: "answered" | "failed";
    created_at: number;
  }>;
}

export class AdminAuthError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "AdminAuthError";
    this.status = status;
  }
}

export function isAdminSessionValid(session: AdminSession | null): boolean {
  return Boolean(session && session.accessToken && session.role === "admin");
}

async function parseErrorDetail(response: Response, fallback: string): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body?.detail === "string") {
      return body.detail;
    }
  } catch {
    // Abaikan jika respons error bukan JSON
  }
  return fallback;
}

async function requestJson<T>(
  url: string,
  init: RequestInit,
  fetchImpl: typeof fetch
): Promise<T> {
  const response = await fetchImpl(url, init);
  if (response.status === 401 || response.status === 403) {
    const detail = await parseErrorDetail(
      response,
      "Sesi admin tidak valid atau akses ditolak."
    );
    throw new AdminAuthError(detail, response.status);
  }
  if (!response.ok) {
    const detail = await parseErrorDetail(
      response,
      `Permintaan gagal (HTTP ${response.status})`
    );
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export async function loginAdmin(
  password: string,
  fetchImpl: typeof fetch = fetch
): Promise<AdminSession> {
  const data = await requestJson<{ access_token: string; role: string }>(
    "/api/auth/login",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role: "admin", password }),
    },
    fetchImpl
  );
  if (data.role !== "admin" || !data.access_token) {
    throw new AdminAuthError("Akses ditolak: akun bukan admin.", 403);
  }
  return { accessToken: data.access_token, role: data.role };
}

export async function fetchDocuments(
  accessToken: string,
  fetchImpl: typeof fetch = fetch
): Promise<DocumentSummary[]> {
  const data = await requestJson<{ documents: DocumentSummary[] }>(
    "/api/documents",
    {
      method: "GET",
      headers: { Authorization: `Bearer ${accessToken}` },
    },
    fetchImpl
  );
  return data.documents;
}

export async function uploadDocument(
  accessToken: string,
  params: { file: File; sumber: string; tahunBerlaku: number },
  fetchImpl: typeof fetch = fetch
): Promise<DocumentUploadResult> {
  const form = new FormData();
  form.append("file", params.file);
  if (params.sumber.trim()) {
    form.append("sumber", params.sumber.trim());
  }
  form.append("tahun_berlaku", String(params.tahunBerlaku));

  return requestJson<DocumentUploadResult>(
    "/api/documents",
    {
      method: "POST",
      headers: { Authorization: `Bearer ${accessToken}` },
      body: form,
    },
    fetchImpl
  );
}

async function setDocumentStatus(
  accessToken: string,
  docId: string,
  action: "deactivate" | "activate",
  fetchImpl: typeof fetch
): Promise<DocumentDeactivateResult> {
  return requestJson<DocumentDeactivateResult>(
    `/api/documents/${encodeURIComponent(docId)}/${action}`,
    {
      method: "PATCH",
      headers: { Authorization: `Bearer ${accessToken}` },
    },
    fetchImpl
  );
}

export async function deactivateDocument(
  accessToken: string,
  docId: string,
  fetchImpl: typeof fetch = fetch
): Promise<DocumentDeactivateResult> {
  return setDocumentStatus(accessToken, docId, "deactivate", fetchImpl);
}

export async function activateDocument(
  accessToken: string,
  docId: string,
  fetchImpl: typeof fetch = fetch
): Promise<DocumentDeactivateResult> {
  return setDocumentStatus(accessToken, docId, "activate", fetchImpl);
}

export async function fetchLogsAnalytics(
  accessToken: string,
  topN: number = 5,
  fetchImpl: typeof fetch = fetch
): Promise<LogsAnalytics> {
  return requestJson<LogsAnalytics>(
    `/api/logs?top_n=${topN}`,
    {
      method: "GET",
      headers: { Authorization: `Bearer ${accessToken}` },
    },
    fetchImpl
  );
}
