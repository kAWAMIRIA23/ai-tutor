"""Ollama HTTP client."""

from __future__ import annotations

import httpx

from app.config import get_settings


def generate(prompt: str, system: str | None = None) -> str:
    """Call Ollama /api/generate and return response text."""
    settings = get_settings()
    url = f"{settings.ollama_base_url.rstrip('/')}/api/generate"
    payload: dict = {
        "model": settings.ollama_model,
        "prompt": prompt,
        "stream": False,
    }
    if system:
        payload["system"] = system

    with httpx.Client(timeout=120.0) as client:
        r = client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
        return (data.get("response") or "").strip()
