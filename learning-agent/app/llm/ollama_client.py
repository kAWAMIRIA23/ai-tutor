"""Ollama HTTP API wrapper for the tutor (local LLM)."""

from __future__ import annotations

import os
from typing import Any


def _message_content(resp: Any) -> str:
    if isinstance(resp, dict):
        return str(resp.get("message", {}).get("content", ""))
    msg = getattr(resp, "message", None)
    if msg is not None:
        return str(getattr(msg, "content", "") or "")
    return ""


def complete_chat_ollama(
    *,
    host: str | None,
    model: str,
    max_tokens: int,
    temperature: float,
    system: str,
    messages: list[dict],
) -> str:
    try:
        from ollama import Client
    except ImportError as e:
        raise ImportError(
            "The `ollama` package is required when model.provider is ollama. "
            "Run: pip install ollama"
        ) from e

    resolved_host = (host or os.getenv("OLLAMA_HOST") or "").strip() or None
    client = Client(host=resolved_host) if resolved_host else Client()
    options = {"num_predict": max_tokens, "temperature": temperature}
    response = client.chat(
        model=model,
        messages=messages,
        system=system,
        options=options,
    )
    text = _message_content(response).strip()
    if not text:
        raise RuntimeError("Ollama returned an empty reply. Check that the model is pulled (`ollama pull <name>`).")
    return text
