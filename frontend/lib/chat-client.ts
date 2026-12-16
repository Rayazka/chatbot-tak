export interface CitationItem {
  sumber: string;
  bagian: string;
  skor: number;
}

export type SseEvent =
  | { event: "token"; data: { token: string } }
  | { event: "citations"; data: { citations: CitationItem[] } }
  | { event: "done"; data: { message_id: string; session_id: string } };

export function parseSseBuffer(buffer: string): {
  events: SseEvent[];
  remainder: string;
} {
  const blocks = buffer.split("\n\n");
  const remainder = blocks.pop() ?? "";
  const events: SseEvent[] = [];

  for (const block of blocks) {
    if (!block.trim()) continue;
    let eventName = "";
    let dataLine = "";
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLine = line.slice(5).trim();
      }
    }
    if (!eventName || !dataLine) continue;
    const parsed = JSON.parse(dataLine);
    if (eventName === "token" || eventName === "citations" || eventName === "done") {
      events.push({ event: eventName, data: parsed } as SseEvent);
    }
  }

  return { events, remainder };
}

export async function streamChat({
  sessionId,
  message,
  onToken,
  onCitations,
  onDone,
  signal,
}: {
  sessionId: string;
  message: string;
  onToken: (token: string) => void;
  onCitations: (citations: CitationItem[]) => void;
  onDone: (meta: { message_id: string; session_id: string }) => void;
  signal?: AbortSignal;
}): Promise<void> {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
    signal,
  });

  if (!response.ok) {
    let detail = `Permintaan gagal (HTTP ${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody?.detail === "string") {
        detail = errBody.detail;
      }
    } catch {
      // Gunakan pesan fallback jika body bukan JSON
    }
    throw new Error(detail);
  }

  if (!response.body) {
    throw new Error("Stream respons tidak tersedia.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  const dispatch = (events: SseEvent[]) => {
    for (const ev of events) {
      if (ev.event === "token") onToken(ev.data.token);
      else if (ev.event === "citations") onCitations(ev.data.citations);
      else if (ev.event === "done") onDone(ev.data);
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    const parsed = parseSseBuffer(buffer);
    buffer = parsed.remainder;
    dispatch(parsed.events);
  }

  if (buffer.trim()) {
    const tail = parseSseBuffer(`${buffer}\n\n`);
    dispatch(tail.events);
  }
}

export async function submitFeedback({
  sessionId,
  messageId,
  rating,
  comment,
}: {
  sessionId: string;
  messageId: string;
  rating: "up" | "down";
  comment?: string;
}): Promise<{ status: string; id: string; rating: "up" | "down" }> {
  const response = await fetch("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_id: sessionId,
      message_id: messageId,
      rating,
      comment: comment || null,
    }),
  });

  if (!response.ok) {
    throw new Error(`Gagal mengirim feedback (HTTP ${response.status})`);
  }
  return response.json();
}
