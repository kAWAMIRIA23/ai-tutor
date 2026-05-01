"""ChromaDB RAG: embed query, retrieve chunks, optional Ollama answer."""

from __future__ import annotations

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from app.config import get_settings
from app.agents.ollama_agent import generate as ollama_generate


_embedder: SentenceTransformer | None = None
_client: chromadb.PersistentClient | None = None


def _get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(get_settings().embedding_model)
    return _embedder


def _get_collection():
    global _client
    settings = get_settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    if _client is None:
        _client = chromadb.PersistentClient(
            path=str(settings.chroma_path),
            settings=Settings(anonymized_telemetry=False),
        )
    return _client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


def retrieve(query: str, k: int | None = None) -> list[dict]:
    collection = _get_collection()
    if collection.count() == 0:
        return []
    settings = get_settings()
    k = k if k is not None else settings.rag_top_k
    k = min(k, collection.count())
    emb = _get_embedder().encode([query]).tolist()
    res = collection.query(
        query_embeddings=emb,
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    items = []
    for doc, meta, dist in zip(
        res["documents"][0],
        res["metadatas"][0],
        res["distances"][0],
    ):
        items.append(
            {
                "text": doc,
                "source": (meta or {}).get("source", "unknown"),
                "score": round(1 - dist, 4),
            }
        )
    return items


def answer_with_context(user_message: str) -> tuple[str, list[str]]:
    chunks = retrieve(user_message)
    if not chunks:
        return (
            "No documents in the vector store yet. Ingest materials into this Chroma collection first.",
            [],
        )
    context_blocks = []
    for i, c in enumerate(chunks, 1):
        context_blocks.append(
            f"[{i} | {c['source']} | relevance {c['score']}]\n{c['text']}"
        )
    context_str = "\n\n---\n\n".join(context_blocks)
    prompt = (
        f"Context from study materials:\n\n{context_str}\n\n"
        f"Question: {user_message}\n\n"
        "Answer using the context. If the context is insufficient, say so briefly."
    )
    answer = ollama_generate(
        prompt,
        system="You are a helpful tutor. Be clear and concise.",
    )
    sources = list({c["source"] for c in chunks})
    return answer, sources
