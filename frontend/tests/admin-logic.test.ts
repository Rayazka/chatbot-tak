import assert from "node:assert/strict";
import test from "node:test";

import {
  AdminAuthError,
  activateDocument,
  deactivateDocument,
  fetchDocuments,
  fetchLogsAnalytics,
  isAdminSessionValid,
  loginAdmin,
} from "../lib/admin-client.ts";

test("isAdminSessionValid hanya mengizinkan peran admin bertoken", () => {
  assert.equal(isAdminSessionValid(null), false);
  assert.equal(isAdminSessionValid({ accessToken: "", role: "admin" }), false);
  assert.equal(isAdminSessionValid({ accessToken: "tok", role: "mahasiswa" }), false);
  assert.equal(isAdminSessionValid({ accessToken: "tok", role: "admin" }), true);
});

test("loginAdmin mengirim kredensial admin dan menolak HTTP 401", async () => {
  const okFetch = async (_url: string, init?: RequestInit) => {
    const body = JSON.parse(String(init?.body));
    assert.equal(body.role, "admin");
    assert.equal(body.password, "secret");
    return new Response(
      JSON.stringify({ access_token: "adm-tok", token_type: "bearer", role: "admin" }),
      { status: 200, headers: { "Content-Type": "application/json" } }
    );
  };

  const session = await loginAdmin("secret", okFetch as typeof fetch);
  assert.deepEqual(session, { accessToken: "adm-tok", role: "admin" });

  const failFetch = async () =>
    new Response(JSON.stringify({ detail: "Kredensial admin tidak valid." }), {
      status: 401,
      headers: { "Content-Type": "application/json" },
    });

  await assert.rejects(
    () => loginAdmin("salah", failFetch as typeof fetch),
    (err: unknown) => err instanceof AdminAuthError && err.status === 401
  );
});

test("endpoint admin menyertakan Bearer token dan melempar AdminAuthError pada 403", async () => {
  const calls: Array<{ url: string; auth: string | null; method: string }> = [];

  const mockFetch = async (url: string, init?: RequestInit) => {
    const headers = new Headers(init?.headers);
    calls.push({
      url,
      auth: headers.get("Authorization"),
      method: init?.method || "GET",
    });
    if (url.includes("/api/documents") && init?.method === "PATCH") {
      return new Response(
        JSON.stringify({
          doc_id: "doc-1",
          status_aktif: url.endsWith("/activate"),
          chunks_updated: 2,
        }),
        { status: 200 }
      );
    }
    if (url.includes("/api/documents")) {
      return new Response(JSON.stringify({ documents: [] }), { status: 200 });
    }
    return new Response(JSON.stringify({ detail: "Forbidden" }), { status: 403 });
  };

  await fetchDocuments("adm-tok", mockFetch as typeof fetch);
  await deactivateDocument("adm-tok", "doc-1", mockFetch as typeof fetch);
  const activated = await activateDocument("adm-tok", "doc-1", mockFetch as typeof fetch);

  assert.equal(calls[0].auth, "Bearer adm-tok");
  assert.equal(calls[1].method, "PATCH");
  assert.equal(calls[1].url, "/api/documents/doc-1/deactivate");
  assert.equal(activated.status_aktif, true);
  assert.equal(calls[2].url, "/api/documents/doc-1/activate");

  await assert.rejects(
    () => fetchLogsAnalytics("mhs-tok", 5, mockFetch as typeof fetch),
    (err: unknown) => err instanceof AdminAuthError && err.status === 403
  );
});
