import time

from config.settings import MAX_HISTORY_TURNS, SESSION_TTL_SECONDS


class InMemorySessionStore:
    """Menyimpan riwayat percakapan per session_id di memori dengan batas TTL."""

    def __init__(
        self,
        ttl_seconds=SESSION_TTL_SECONDS,
        max_turns=MAX_HISTORY_TURNS,
        clock=None,
    ):
        self.ttl_seconds = ttl_seconds
        self.max_turns = max_turns
        self._clock = clock or time.monotonic
        self._sessions = {}

    def _purge_expired(self, now):
        expired = [
            sid for sid, entry in self._sessions.items() if now > entry["expires_at"]
        ]
        for sid in expired:
            del self._sessions[sid]

    def get_history(self, session_id):
        now = self._clock()
        self._purge_expired(now)
        entry = self._sessions.get(session_id)
        if entry is None:
            return []
        return [dict(msg) for msg in entry["messages"]]

    def append_turn(self, session_id, question, response):
        now = self._clock()
        self._purge_expired(now)
        entry = self._sessions.get(session_id)
        messages = list(entry["messages"]) if entry else []
        messages.append({"role": "user", "content": question})
        messages.append({"role": "assistant", "content": response})
        max_messages = self.max_turns * 2
        if len(messages) > max_messages:
            messages = messages[-max_messages:]
        self._sessions[session_id] = {
            "messages": messages,
            "expires_at": now + self.ttl_seconds,
        }

    def clear(self, session_id):
        self._sessions.pop(session_id, None)
