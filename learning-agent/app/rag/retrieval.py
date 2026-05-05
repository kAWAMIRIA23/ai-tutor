"""ChromaDB + embedding retrieval for study materials."""


def retrieve_context(query: str, collection, embed_model, n_results: int = 5) -> list[dict]:
    """
    Embed the query and fetch the most semantically relevant
    chunks from ChromaDB.
    """
    query_embedding = embed_model.encode([query]).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    context_items = []
    for chunk, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        context_items.append(
            {
                "text": chunk,
                "source": meta.get("source", "unknown"),
                "relevance_score": round(1 - dist, 3),
                "chunk_index": meta.get("chunk_index", 0),
            }
        )

    context_items.sort(key=lambda x: x["relevance_score"], reverse=True)
    return context_items
