"""Embedding helper: Ollama only."""

from __future__ import annotations

from llm.ollama_client import OllamaClient
from rag.ingestion import DocumentChunk
from utils.config import get_settings


async def embed_chunks(
    client: OllamaClient,
    chunks: list[DocumentChunk],
) -> list[list[float]]:
    if not chunks:
        return []
    texts = [c.text for c in chunks]
    return await client.embed(texts, model=get_settings().ollama_embed_model)
