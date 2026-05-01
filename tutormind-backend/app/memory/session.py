"""In-memory session store with TTL-based expiry."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from app.config import get_settings


@dataclass
class Session:
    session_id: str
    created_at: float
    messages: list[dict[str, Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


class SessionStore:
    def __init__(self, ttl_seconds: int | None = None) -> None:
        self._ttl = ttl_seconds if ttl_seconds is not None else get_settings().session_ttl_seconds
        self._sessions: dict[str, Session] = {}
        self._lock = threading.RLock()

    def create(self) -> Session:
        sid = str(uuid4())
        now = time.time()
        sess = Session(session_id=sid, created_at=now)
        with self._lock:
            self._purge_locked()
            self._sessions[sid] = sess
        return sess

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            self._purge_locked()
            return self._sessions.get(session_id)

    def append_message(self, session_id: str, role: str, content: str) -> None:
        with self._lock:
            sess = self._sessions.get(session_id)
            if not sess:
                return
            sess.messages.append({"role": role, "content": content, "ts": time.time()})

    def _purge_locked(self) -> None:
        cutoff = time.time() - self._ttl
        stale = [sid for sid, s in self._sessions.items() if s.created_at < cutoff]
        for sid in stale:
            del self._sessions[sid]


_store: SessionStore | None = None


def get_session_store() -> SessionStore:
    global _store
    if _store is None:
        _store = SessionStore()
    return _store
