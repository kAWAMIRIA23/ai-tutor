"""
MCP stdio server: expose the RAG tutor as tools for Cursor or other MCP clients.

Run from project root (learning-agent/):
  python main.py mcp

Or: python app/mcp_server.py  (also chdirs to project root)

Stdout is reserved for the MCP JSON-RPC stream; logs go to logs/tutor.log when the
tutor or ingest runs (see LEARNING_AGENT_MCP in agent/ingest logging).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# MCP mode before importing app modules (affects logging handlers).
os.environ["LEARNING_AGENT_MCP"] = "1"

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

_APP_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _APP_DIR.parent

sys.path.insert(0, str(_APP_DIR))
os.chdir(_PROJECT_ROOT)
load_dotenv(_PROJECT_ROOT / ".env")

MCP_SERVER_VERSION = "1.1.0"

mcp = FastMCP(
    "learning-agent-tutor",
    instructions=(
        "AI tutor backed by ChromaDB (ingested PDFs/txt/md from data/raw). "
        "Use tutor_info first if you need paths or model settings. "
        "Use tutor_ask for questions grounded in the user's materials; tutor_ingest after new files; "
        "tutor_stats or tutor_sources for inventory; tutor_reset_history to clear chat memory only."
    ),
)

_agent = None


def _json(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False)


def _get_agent():
    global _agent
    if _agent is None:
        from agent import TutorAgent

        _agent = TutorAgent()
    return _agent


@mcp.tool()
def tutor_info() -> str:
    """Describe this MCP server: tool names, config paths, model provider, and Chroma collection (no secrets)."""
    try:
        from db_models import load_config

        config = load_config()
        model = config.get("model") or {}
        db = config.get("database") or {}
        data = config.get("data") or {}
        emb = config.get("embeddings") or {}
        out = {
            "mcp_server_version": MCP_SERVER_VERSION,
            "tools": [
                "tutor_info",
                "tutor_ask",
                "tutor_ingest",
                "tutor_stats",
                "tutor_sources",
                "tutor_reset_history",
            ],
            "model": {
                "provider": model.get("provider"),
                "name": model.get("name"),
                "base_url": model.get("base_url"),
            },
            "database": {
                "path": db.get("path"),
                "collection": db.get("collection"),
            },
            "data": {
                "raw_path": data.get("raw_path"),
                "processed_path": data.get("processed_path"),
                "supported_formats": data.get("supported_formats"),
            },
            "embeddings": {"model": emb.get("model")},
            "logging": {"path": (config.get("logging") or {}).get("path")},
        }
        return _json(out)
    except Exception as e:
        return _json({"error": str(e)})


@mcp.tool()
def tutor_ask(question: str) -> str:
    """
    Ask the tutor a question; retrieval uses ChromaDB chunks from ingested files.
    Returns JSON with keys: answer (string), sources (list of filenames), or error.
    """
    q = (question or "").strip()
    if not q:
        return _json({"error": "question is empty", "answer": None, "sources": []})
    try:
        answer, sources = _get_agent().ask(q)
    except Exception as e:
        return _json({"error": str(e), "answer": None, "sources": []})
    return _json({"answer": answer, "sources": sources})


@mcp.tool()
def tutor_ingest() -> str:
    """
    Scan data/raw for supported files, embed, and upsert into ChromaDB.
    Skips unchanged files (content hash). Returns JSON: ok, new_chunks, or error.
    """
    try:
        from ingest import ingest_documents

        n = ingest_documents()
        return _json({"ok": True, "new_chunks": n})
    except Exception as e:
        return _json({"ok": False, "error": str(e), "new_chunks": 0})


@mcp.tool()
def tutor_stats() -> str:
    """Chroma stats: chunk count, collection name, unique source filenames; conversation_turns if a tutor session exists."""
    try:
        from db_models import get_chroma_client, get_db_stats, get_or_create_collection, load_config

        config = load_config()
        client = get_chroma_client(config)
        collection = get_or_create_collection(client, config)
        stats = get_db_stats(collection)
        out = {
            "total_chunks": stats["total_chunks"],
            "collection_name": stats["collection_name"],
            "unique_sources": stats["unique_sources"],
            "source_count": stats["source_count"],
            "conversation_turns": (len(_agent.history) // 2) if _agent is not None else None,
        }
        return _json(out)
    except Exception as e:
        return _json({"error": str(e)})


@mcp.tool()
def tutor_sources() -> str:
    """Return JSON { \"sources\": [filenames...] } from Chroma metadata (same filenames as tutor_stats.unique_sources)."""
    try:
        from db_models import get_chroma_client, get_db_stats, get_or_create_collection, load_config

        config = load_config()
        client = get_chroma_client(config)
        collection = get_or_create_collection(client, config)
        stats = get_db_stats(collection)
        return _json({"sources": stats.get("unique_sources") or []})
    except Exception as e:
        return _json({"error": str(e), "sources": []})


@mcp.tool()
def tutor_reset_history() -> str:
    """Clear in-memory multi-turn chat for this process only (does not delete Chroma data)."""
    global _agent
    if _agent is None:
        return _json({"ok": True, "message": "No tutor session loaded; nothing to reset."})
    _agent.reset_history()
    return _json({"ok": True, "message": "Conversation history cleared."})


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
