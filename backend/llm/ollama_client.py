"""Async Ollama HTTP client: chat, streaming chat, embeddings."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from utils.config import Settings, get_settings


class OllamaClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._base = self._settings.ollama_base_url.rstrip("/")
        self._timeout = httpx.Timeout(self._settings.http_timeout_seconds)

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(base_url=self._base, timeout=self._timeout)

    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        system: str | None = None,
        stream: bool = False,
    ) -> str:
        """Non-streaming chat; returns full assistant text."""
        model = model or self._settings.ollama_chat_model
        payload: dict[str, Any] = {"model": model, "messages": messages, "stream": False}
        if system:
            payload["system"] = system
        async with self._client() as client:
            r = await client.post("/api/chat", json=payload)
            r.raise_for_status()
            data = r.json()
            return (data.get("message") or {}).get("content") or ""

    async def stream_chat(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        system: str | None = None,
    ) -> AsyncIterator[str]:
        """Yield text deltas from Ollama streamed /api/chat."""
        model = model or self._settings.ollama_chat_model
        payload: dict[str, Any] = {"model": model, "messages": messages, "stream": True}
        if system:
            payload["system"] = system
        async with self._client() as client:
            async with client.stream("POST", "/api/chat", json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    msg = obj.get("message") or {}
                    piece = msg.get("content") or ""
                    if piece:
                        yield piece

    async def embed(
        self,
        texts: list[str],
        *,
        model: str | None = None,
    ) -> list[list[float]]:
        """Return one embedding vector per input string (Ollama /api/embeddings)."""
        model = model or self._settings.ollama_embed_model
        out: list[list[float]] = []
        async with self._client() as client:
            for text in texts:
                payload = {"model": model, "input": text}
                r = await client.post("/api/embeddings", json=payload)
                r.raise_for_status()
                data = r.json()
                emb = data.get("embedding")
                if not emb:
                    raise RuntimeError(f"Ollama embed response missing embedding: {data}")
                out.append(emb)
        return out

    async def ping(self) -> bool:
        try:
            async with self._client() as client:
                r = await client.get("/api/tags")
                return r.status_code == 200
        except OSError:
            return False
