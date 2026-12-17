import threading
import time
from pathlib import Path

from backend.app.storage import atomic_write_json, load_json
from config.settings import MAX_HISTORY_TURNS, SESSION_TTL_SECONDS


class InMemorySessionStore:
    """Menyimpan riwayat percakapan per session_id dengan TTL dan opsi file JSON."""

    def __init__(
        self,
        ttl_seconds=SESSION_TTL_SECONDS,
        max_turns=MAX_HISTORY_TURNS,
        clock=None,
        path=None,
    ):
        self.ttl_seconds = ttl_seconds
        self.max_turns = max_turns
        self._clock = clock or time.time
        self.path = Path(path) if path else None
        self._lock = threading.RLock()
        self._sessions = {}
        if self.path is not None:
            loaded = load_json(self.path, {})
            if isinstance(loaded, dict):
                self._sessions = loaded

    def _save(self):
        if self.path is not None:
            atomic_write_json(self.path, self._sessions)

    def _purge_expired(self, now):
        expired = [
            sid for sid, entry in self._sessions.items() if now > entry["expires_at"]
        ]
        for sid in expired:
            del self._sessions[sid]
        if expired:
            self._save()

    def get_history(self, session_id):
        with self._lock:
            now = self._clock()
            self._purge_expired(now)
            entry = self._sessions.get(session_id)
            if entry is None:
                return []
            return [dict(msg) for msg in entry["messages"]]

    def append_turn(self, session_id, question, response):
        with self._lock:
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
            self._save()

    def clear(self, session_id):
        with self._lock:
            if session_id in self._sessions:
                self._sessions.pop(session_id, None)
                self._save()
