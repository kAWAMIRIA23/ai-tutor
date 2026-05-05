"""Prompt assembly for RAG turns."""


def build_rag_prompt(question: str, context_items: list[dict]) -> str:
    """
    Combine retrieved context chunks with the user's question
    into a single prompt for the LLM.
    """
    context_blocks = []
    for i, item in enumerate(context_items, 1):
        context_blocks.append(
            f"[Excerpt {i} | Source: {item['source']} | Relevance: {item['relevance_score']}]\n"
            f"{item['text']}"
        )

    context_str = "\n\n" + "-" * 40 + "\n\n".join(context_blocks)

    return f"""Here are relevant excerpts from the student's study materials:

{context_str}

{'-' * 40}

Student's question: {question}

Please answer based on the excerpts above. If the answer isn't clearly covered, say so and offer general educational guidance."""
