"""Lightweight intent detection (replace with LLM / classifier later)."""

from app.schemas.models import Intent


def classify_intent(message: str) -> Intent:
    text = message.lower().strip()
    mcp_markers = ("mcp", "tool", "invoke", "run command", "browser")
    rag_markers = ("according to", "document", "notes", "material", "lecture", "what does the")

    if any(m in text for m in mcp_markers):
        return Intent.mcp
    if any(m in text for m in rag_markers):
        return Intent.rag
    if len(text) < 3:
        return Intent.unclear
    return Intent.general
