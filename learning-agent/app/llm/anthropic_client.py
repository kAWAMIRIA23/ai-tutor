"""Anthropic Messages API wrapper for the tutor."""

from __future__ import annotations

import os

import anthropic


def create_anthropic_client() -> anthropic.Anthropic:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY not found. Please set it in your .env file."
        )
    return anthropic.Anthropic(api_key=api_key)


def complete_chat(
    client: anthropic.Anthropic,
    *,
    model: str,
    max_tokens: int,
    system: str,
    messages: list[dict],
) -> str:
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    )
    return response.content[0].text
