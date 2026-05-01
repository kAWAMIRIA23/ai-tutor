"""Multi-agent router: intent → RAG / Ollama / MCP."""

from app.agents import intent_classifier, mcp_agent, ollama_agent, rag_agent
from app.schemas.models import Intent


def run_turn(message: str) -> tuple[str, Intent, list[str]]:
    intent = intent_classifier.classify_intent(message)

    if intent == Intent.rag:
        reply, sources = rag_agent.answer_with_context(message)
        return reply, intent, sources

    if intent == Intent.mcp:
        reply = mcp_agent.run_mcp_tools_hint(message)
        return reply, intent, []

    if intent == Intent.unclear:
        reply = ollama_generate_safe(
            "The user said something very short or unclear. "
            "Ask one friendly clarifying question.\n\n"
            f"User: {message}"
        )
        return reply, intent, []

    reply = ollama_generate_safe(message)
    return reply, intent, []


def ollama_generate_safe(message: str) -> str:
    try:
        return ollama_agent.generate(
            message,
            system="You are a helpful study assistant.",
        )
    except Exception as exc:
        return f"(Ollama unavailable: {exc})"
