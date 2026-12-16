import assert from "node:assert/strict";
import test from "node:test";

import { parseSseBuffer } from "../lib/chat-client.ts";
import { parseMarkdownBlocks, sanitizeUrl } from "../lib/markdown.ts";
import { QUICK_PROMPTS } from "../lib/quick-prompts.ts";

test("QUICK_PROMPTS berisi tepat 5 prompt utama layanan TAK", () => {
  assert.equal(QUICK_PROMPTS.length, 5);
  for (const item of QUICK_PROMPTS) {
    assert.ok(item.label.length > 0);
    assert.ok(item.prompt.length > 10);
  }
});

test("parseSseBuffer mem-parsing event token, citations, dan done bertahap", () => {
  const chunk =
    'event: token\ndata: {"token":"Minimal "}\n\n' +
    'event: token\ndata: {"token":"60 poin."}\n\n' +
    'event: citations\ndata: {"citations":[{"sumber":"SK TAK 2025","bagian":"Pasal 4","skor":0.91}]}\n\n' +
    'event: done\ndata: {"message_id":"msg-1","session_id":"sess-1"}\n\n' +
    'event: token\ndata: {"token":"sisa-terpotong';

  const { events, remainder } = parseSseBuffer(chunk);
  assert.equal(events.length, 4);
  assert.deepEqual(events[0], { event: "token", data: { token: "Minimal " } });
  assert.deepEqual(events[2], {
    event: "citations",
    data: { citations: [{ sumber: "SK TAK 2025", bagian: "Pasal 4", skor: 0.91 }] },
  });
  assert.deepEqual(events[3], {
    event: "done",
    data: { message_id: "msg-1", session_id: "sess-1" },
  });
  assert.ok(remainder.startsWith("event: token"));
});

test("parseMarkdownBlocks mem-parsing daftar dan tabel Markdown serta menolak URL berbahaya", () => {
  const md = [
    "Syarat utama:",
    "- Poin minimal 60",
    "- Lulus PKKMB",
    "",
    "| Angkatan | Minimal Poin |",
    "| --- | --- |",
    "| 2022 | 60 |",
  ].join("\n");

  const blocks = parseMarkdownBlocks(md);
  assert.equal(blocks[0].type, "paragraph");
  assert.equal(blocks[1].type, "list");
  assert.deepEqual(blocks[1].items, ["Poin minimal 60", "Lulus PKKMB"]);
  assert.equal(blocks[2].type, "table");
  assert.deepEqual(blocks[2].headers, ["Angkatan", "Minimal Poin"]);
  assert.deepEqual(blocks[2].rows, [["2022", "60"]]);

  assert.equal(sanitizeUrl("https://situ-kem.telkomuniversity.ac.id/tak"), "https://situ-kem.telkomuniversity.ac.id/tak");
  assert.equal(sanitizeUrl("javascript:alert(1)"), null);
});
