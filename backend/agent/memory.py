"""Short-term chat memory and optional long-term learning file."""

from __future__ import annotations

import json
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from utils.config import Settings, get_settings


@dataclass
class ShortTermMemory:
    session_id: str
    messages: deque[dict[str, Any]]

    def append(self, role: str, content: str) -> None:
        self.messages.append({"role": role, "content": content, "ts": time.time()})

    def as_chat_list(self) -> list[dict[str, str]]:
        return [{"role": m["role"], "content": m["content"]} for m in self.messages]


@dataclass
class LongTermMemory:
    weak_topics: list[str] = field(default_factory=list)
    quiz_attempts: list[dict[str, Any]] = field(default_factory=list)
    notes: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> LongTermMemory:
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls(
                weak_topics=list(data.get("weak_topics") or []),
                quiz_attempts=list(data.get("quiz_attempts") or []),
                notes=dict(data.get("notes") or {}),
            )
        except (json.JSONDecodeError, OSError):
            return cls()

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "weak_topics": self.weak_topics,
                    "quiz_attempts": self.quiz_attempts[-100:],
                    "notes": self.notes,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )


class MemoryManager:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._lock = threading.RLock()
        self._sessions: dict[str, ShortTermMemory] = {}
        self._long = LongTermMemory.load(self._settings.memory_file)

    @property
    def long_term(self) -> LongTermMemory:
        return self._long

    def persist_long_term(self) -> None:
        self._long.save(self._settings.memory_file)

    def get_or_create_session(self, session_id: str | None) -> tuple[str, ShortTermMemory]:
        max_m = self._settings.short_term_max_messages
        with self._lock:
            if session_id and session_id in self._sessions:
                return session_id, self._sessions[session_id]
            sid = session_id or str(uuid.uuid4())
            mem = ShortTermMemory(sid, deque(maxlen=max_m))
            self._sessions[sid] = mem
            return sid, mem

    def push_user(self, session_id: str | None, content: str) -> tuple[str, ShortTermMemory]:
        sid, mem = self.get_or_create_session(session_id)
        mem.append("user", content)
        return sid, mem

    def push_assistant(self, session_id: str, content: str) -> None:
        with self._lock:
            if session_id in self._sessions:
                self._sessions[session_id].append("assistant", content)

    def note_weak_topic(self, topic: str) -> None:
        t = topic.strip()
        if not t or t in self._long.weak_topics:
            return
        self._long.weak_topics.append(t)
        if len(self._long.weak_topics) > 50:
            self._long.weak_topics = self._long.weak_topics[-50:]
        self.persist_long_term()

    def record_quiz(self, topic: str, difficulty: str, count: int) -> None:
        self._long.quiz_attempts.append(
            {"topic": topic, "difficulty": difficulty, "question_count": count, "ts": time.time()}
        )
        self.persist_long_term()
