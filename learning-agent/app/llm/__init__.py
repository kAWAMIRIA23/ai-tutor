"""LLM backends: Ollama (local) or Anthropic (cloud). Vector store stays in `db_models` (ChromaDB)."""

from __future__ import annotations

from typing import Any


def complete_tutor_chat(
    config: dict[str, Any],
    *,
    system: str,
    messages: list[dict[str, str]],
) -> str:
    model_cfg = config["model"]
    provider = str(model_cfg.get("provider", "anthropic")).lower().strip()
    name = str(model_cfg["name"])
    max_tokens = int(model_cfg.get("max_tokens", 1024))
    temperature = float(model_cfg.get("temperature", 0.7))

    if provider == "ollama":
        from llm.ollama_client import complete_chat_ollama

        base = model_cfg.get("base_url") or model_cfg.get("ollama_host")
        return complete_chat_ollama(
            host=str(base).strip() if base else None,
            model=name,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            messages=messages,
        )

    if provider == "anthropic":
        from llm.anthropic_client import complete_chat, create_anthropic_client

        client = create_anthropic_client()
        return complete_chat(
            client,
            model=name,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
        )

    raise ValueError(
        f"Unknown model.provider {provider!r}. Use 'ollama' or 'anthropic' in configs/config.yaml."
    )


def __getattr__(name: str):
    if name == "complete_chat":
        from llm.anthropic_client import complete_chat

        return complete_chat
    if name == "create_anthropic_client":
        from llm.anthropic_client import create_anthropic_client

        return create_anthropic_client
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["complete_tutor_chat", "complete_chat", "create_anthropic_client"]
