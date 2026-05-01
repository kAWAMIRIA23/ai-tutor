"""
MCP stdio server: expose the RAG tutor as tools for Cursor or other MCP clients.

Run from project root (learning-agent/) with cwd set to this directory:
  python app/mcp_server.py

Loads .env from project root and resolves config paths relative to the repo.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

_APP_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _APP_DIR.parent

sys.path.insert(0, str(_APP_DIR))
os.chdir(_PROJECT_ROOT)
load_dotenv(_PROJECT_ROOT / ".env")

mcp = FastMCP("learning-agent-tutor")

_agent = None


def _get_agent():
    global _agent
    if _agent is None:
        from agent import TutorAgent

        _agent = TutorAgent()
    return _agent


@mcp.tool()
def tutor_ask(question: str) -> str:
    """Ask the RAG tutor using ingested materials in ChromaDB. Returns JSON: answer, sources (filenames), or error."""
    try:
        answer, sources = _get_agent().ask(question)
    except Exception as e:
        return json.dumps({"error": str(e), "answer": None, "sources": []})
    return json.dumps({"answer": answer, "sources": sources})


@mcp.tool()
def tutor_ingest() -> str:
    """Ingest new or changed files from data/raw into the vector database (skips unchanged files by hash)."""
    try:
        from ingest import ingest_documents

        n = ingest_documents()
        return json.dumps({"ok": True, "new_chunks": n})
    except Exception as e:
        return json.dumps({"ok": False, "error": str(e), "new_chunks": 0})


@mcp.tool()
def tutor_stats() -> str:
    """Return chunk counts, collection name, and list of source filenames. conversation_turns is set if the tutor session was started."""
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
    return json.dumps(out)


@mcp.tool()
def tutor_reset_history() -> str:
    """Clear the tutor's in-memory chat history for this MCP server process."""
    global _agent
    if _agent is None:
        return json.dumps({"ok": True, "message": "No tutor session loaded; nothing to reset."})
    _agent.reset_history()
    return json.dumps({"ok": True, "message": "Conversation history cleared."})


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
