"""
Tutor orchestration: RAG + MCP-style tools + Ollama, with citations enforcement (light).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from agent.memory import MemoryManager
from llm.ollama_client import OllamaClient
from mcp.tools import SearchKnowledgeInput, ToolContext, ToolRegistry
from rag.vector_store import FaissVectorStore
from utils.config import get_settings


def _enrich_reply_with_sources(reply: str, source_files: list[str]) -> str:
    """If model omitted citations, append explicit source list."""
    if not source_files:
        return reply
    missing = [f for f in source_files if f and f not in reply]
    if not missing:
        return reply
    tail = "\n\n(Sources used: " + ", ".join(sorted(set(source_files))) + ")"
    return reply + tail


class TutorAgent:
    def __init__(
        self,
        ollama: OllamaClient,
        store: FaissVectorStore,
        memory: MemoryManager,
    ) -> None:
        self._ollama = ollama
        self._store = store
        self._memory = memory
        self._ctx = ToolContext(ollama=ollama, store=store)
        self._tools = ToolRegistry(self._ctx)

    @property
    def tools(self) -> ToolRegistry:
        return self._tools

    async def chat(
        self,
        message: str,
        *,
        session_id: str | None = None,
        difficulty: str | None = None,
    ) -> tuple[str, str, dict[str, Any]]:
        """Returns (reply, session_id, meta with sources)."""
        settings = get_settings()
        sid, stm = self._memory.push_user(session_id, message)

        self._store.load()
        rag_meta: dict[str, Any] = {"sources": []}
        context_block = ""

        if self._store.count > 0:
            out = await self._ctx.search_kb(SearchKnowledgeInput(query=message))
            if out.context.strip():
                context_block = (
                    "Relevant excerpts from the learner's materials:\n\n"
                    + out.context
                    + "\n\nUse these when answering and cite filenames."
                )
                rag_meta["sources"] = [s.model_dump() for s in out.sources]

        weak_hint = ""
        if self._memory.long_term.weak_topics:
            weak_hint = (
                "Learner has struggled with (follow up gently if related): "
                + ", ".join(self._memory.long_term.weak_topics[-5:])
            )

        level_hint = f"Learner preferred level: {difficulty}." if difficulty else ""
        extra = "\n".join(x for x in (weak_hint, level_hint) if x)
        sys_parts = [settings.tutor_system_prompt]
        if extra:
            sys_parts.append(extra)
        system = "\n\n".join(sys_parts)

        user_content = message
        if context_block:
            user_content = context_block + "\n\n---\n\nLearner question:\n" + message

        history = stm.as_chat_list()[:-1]
        messages = list(history) + [{"role": "user", "content": user_content}]

        reply = await self._ollama.chat(messages, system=system)

        files = [s.get("file", "") for s in rag_meta.get("sources", [])]
        reply = _enrich_reply_with_sources(reply, [f for f in files if f])

        if any(
            phrase in message.lower()
            for phrase in ("don't get", "dont get", "confused", "hard time", "struggling")
        ):
            self._memory.note_weak_topic(message[:120])

        self._memory.push_assistant(sid, reply)
        return reply, sid, rag_meta

    async def stream_chat(
        self,
        message: str,
        *,
        session_id: str | None = None,
        difficulty: str | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield SSE-friendly dicts: meta, delta, end."""
        settings = get_settings()
        sid, stm = self._memory.push_user(session_id, message)

        self._store.load()
        rag_meta: dict[str, Any] = {"sources": []}
        context_block = ""

        if self._store.count > 0:
            out = await self._ctx.search_kb(SearchKnowledgeInput(query=message))
            if out.context.strip():
                context_block = (
                    "Relevant excerpts from the learner's materials:\n\n"
                    + out.context
                    + "\n\nUse these when answering and cite filenames."
                )
                rag_meta["sources"] = [s.model_dump() for s in out.sources]

        yield {"event": "meta", "session_id": sid, "sources": rag_meta.get("sources", [])}

        weak_hint = ""
        if self._memory.long_term.weak_topics:
            weak_hint = (
                "Learner has struggled with: "
                + ", ".join(self._memory.long_term.weak_topics[-5:])
            )
        level_hint = f"Learner preferred level: {difficulty}." if difficulty else ""
        extra = "\n".join(x for x in (weak_hint, level_hint) if x)
        sys_parts = [settings.tutor_system_prompt]
        if extra:
            sys_parts.append(extra)
        system = "\n\n".join(sys_parts)

        user_content = message
        if context_block:
            user_content = context_block + "\n\n---\n\nLearner question:\n" + message

        history = stm.as_chat_list()[:-1]
        messages = list(history) + [{"role": "user", "content": user_content}]

        parts: list[str] = []
        async for delta in self._ollama.stream_chat(messages, system=system):
            parts.append(delta)
            yield {"event": "delta", "text": delta}

        body = "".join(parts)
        files = [s.get("file", "") for s in rag_meta.get("sources", [])]
        full = _enrich_reply_with_sources(body, [f for f in files if f])
        citation_suffix = full[len(body) :]
        if citation_suffix:
            yield {"event": "delta", "text": citation_suffix}

        if any(
            phrase in message.lower()
            for phrase in ("don't get", "dont get", "confused", "hard time", "struggling")
        ):
            self._memory.note_weak_topic(message[:120])

        self._memory.push_assistant(sid, full)
        yield {"event": "end", "session_id": sid}

    async def explain_mode(
        self,
        concept: str,
        *,
        level: str = "beginner",
        session_id: str | None = None,
    ) -> tuple[str, str, dict[str, Any]]:
        """Structured explanation + RAG context when available."""
        sid, _stm = self._memory.push_user(session_id, f"Deep explanation: {concept}")

        self._store.load()
        rag_meta: dict[str, Any] = {"sources": []}
        rag_context = ""
        if self._store.count > 0:
            out = await self._ctx.search_kb(SearchKnowledgeInput(query=concept))
            if out.context.strip():
                rag_context = out.context
                rag_meta["sources"] = [s.model_dump() for s in out.sources]

        expl = await self._tools.call("explain_concept", {"concept": concept, "level": level})
        ej = expl.model_dump()

        parts = [
            f"**Simple:** {ej.get('simple_explanation', '')}",
            f"**Deeper:** {ej.get('deeper_explanation', '')}",
            f"**Example:** {ej.get('example', '')}",
        ]
        if rag_context:
            parts.insert(0, "From your materials:\n" + rag_context[:6000])

        reply = "\n\n".join(parts)
        files = [s.get("file", "") for s in rag_meta.get("sources", [])]
        reply = _enrich_reply_with_sources(reply, [f for f in files if f])

        self._memory.push_assistant(sid, reply)
        return reply, sid, rag_meta
