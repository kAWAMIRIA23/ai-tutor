"""Semantic retrieval: Ollama embed + FAISS + context JSON."""

from __future__ import annotations

from typing import Any

from llm.ollama_client import OllamaClient
from rag.vector_store import FaissVectorStore
from utils.config import get_settings


async def retrieve(
    client: OllamaClient,
    store: FaissVectorStore,
    query: str,
    *,
    top_k: int | None = None,
    metadata_filter: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Return { "context": str, "sources": [ { "text", "file", "score", ... } ] }
    metadata_filter: optional substring match on payload keys topic/source/difficulty.
    """
    settings = get_settings()
    k = top_k if top_k is not None else settings.rag_top_k
    store.load()
    if store.count == 0:
        return {"context": "", "sources": []}

    qvec = (await client.embed([query], model=settings.ollama_embed_model))[0]
    hits = store.search(qvec, k)

    filtered: list[tuple[int, float, dict[str, Any]]] = []
    for idx, score, meta in hits:
        ok = True
        if metadata_filter:
            for fk, fv in metadata_filter.items():
                mv = str(meta.get(fk, "") or "")
                if fv.lower() not in mv.lower():
                    ok = False
                    break
        if ok:
            filtered.append((idx, score, meta))

    if not filtered:
        filtered = list(hits)

    sources: list[dict[str, Any]] = []
    blocks: list[str] = []
    for _i, (idx, score, meta) in enumerate(filtered, start=1):
        text = str(meta.get("text", ""))
        file = str(meta.get("file", meta.get("source", "unknown")))
        entry = {
            "text": text[:2000],
            "file": file,
            "score": round(score, 4),
            "chunk_index": meta.get("chunk_index"),
            "topic": meta.get("topic"),
        }
        sources.append(entry)
        blocks.append(f"[{file} | chunk {meta.get('chunk_index', '?')} | score {score:.4f}]\n{text}")

    context = "\n\n---\n\n".join(blocks)
    return {"context": context, "sources": sources}
