"""
main.py
-------
Entry point for your AI Tutor Agent.

Usage:
  python main.py           -> Start the interactive tutor chat
  python main.py ingest    -> Ingest documents from data/raw/
  python main.py stats     -> Show database stats
  python main.py reset     -> Wipe the database and start fresh
  python main.py mcp       -> Start MCP stdio server (for Cursor)
  python main.py serve     -> Start FastAPI for ai-study-buddy (default PORT=8010)

In-chat commands:
  /ingest    -> Re-run ingestion without restarting
  /reset     -> Clear conversation history
  /stats     -> Show DB stats
  /sources   -> List all ingested source files
  /help      -> Show help
  /quit      -> Exit
"""

import os
import sys
from pathlib import Path


def _ensure_utf8_stdio() -> None:
    """Prefer UTF-8 on stdout/stderr when the host supports it (helps Windows consoles)."""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError, AttributeError):
                pass


_ensure_utf8_stdio()

# Resolve imports from app/ (agent, ingest, db_models)
sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))

from dotenv import load_dotenv

load_dotenv()


# ---------------------------------------------------------------------------
#  Banner & Help
# ---------------------------------------------------------------------------

def print_banner():
    print("""
====================================================
              AI TUTOR AGENT
         Your personal study companion
====================================================
  Commands:
    /ingest    -> Load new documents from data/raw/
    /reset     -> Clear conversation history
    /stats     -> Show database info
    /sources   -> List ingested study materials
    /help      -> Show this help message
    /quit      -> Exit

  Drop study materials (.pdf, .txt, .md) into:
    data/raw/
  Then type /ingest to load them.

  MCP (Cursor):     python main.py mcp
  Web API (UI):    python main.py serve
====================================================""")


def print_help():
    print("""
+-- Available Commands ----------------------------+
|  /ingest    Load documents from data/raw/          |
|  /reset     Clear conversation (start fresh)       |
|  /stats     Show DB chunk count and sources        |
|  /sources   List all loaded study materials        |
|  /help      Show this message                      |
|  /quit      Exit the tutor                         |
+---------------------------------------------------+
Just type your question normally to ask the tutor!
""")


# ---------------------------------------------------------------------------
#  Commands
# ---------------------------------------------------------------------------

def run_ingest():
    """Run the ingestion pipeline."""
    from ingest import ingest_documents

    print("\nStarting ingestion pipeline...\n")
    count = ingest_documents()
    if count == 0:
        print("\nTip: Drop .pdf, .txt, or .md files into 'data/raw/' and try again.\n")
    else:
        print(f"\nDone. {count} new chunks added to the database.\n")


def show_stats(tutor=None):
    """Print database statistics."""
    if tutor:
        stats = tutor.get_stats()
        print(f"""
Agent Stats:
   Collection      : {stats['collection_name']}
   Total chunks    : {stats['total_chunks']}
   Unique sources  : {stats['source_count']}
   Conversation    : {stats['conversation_turns']} turn(s)
""")
    else:
        from db_models import load_config, get_chroma_client, get_or_create_collection, get_db_stats

        config = load_config()
        client = get_chroma_client(config)
        collection = get_or_create_collection(client, config)
        stats = get_db_stats(collection)
        print(f"""
Database Stats:
   Collection   : {stats['collection_name']}
   Total chunks : {stats['total_chunks']}
   Sources      : {stats['source_count']}
""")


def show_sources(tutor):
    """List all ingested source files."""
    stats = tutor.get_stats()
    sources = stats.get("unique_sources", [])
    if not sources:
        print("\nNo sources loaded yet. Run /ingest first.\n")
    else:
        print(f"\nLoaded study materials ({len(sources)} file(s)):")
        for i, src in enumerate(sources, 1):
            print(f"   {i}. {src}")
        print()


def reset_db():
    """Wipe the entire database."""
    from db_models import load_config, get_chroma_client, reset_collection

    confirm = input("WARNING: This will delete ALL ingested data. Type 'yes' to confirm: ").strip()
    if confirm.lower() == "yes":
        config = load_config()
        client = get_chroma_client(config)
        reset_collection(client, config)
        print("Database wiped. Run ingestion again to reload documents.\n")
    else:
        print("Cancelled.\n")


# ---------------------------------------------------------------------------
#  Main Chat Loop
# ---------------------------------------------------------------------------

def run_agent():
    """Start the interactive tutor chat loop."""
    from agent import TutorAgent

    print("\nInitialising Tutor Agent...\n")

    try:
        tutor = TutorAgent()
    except EnvironmentError as e:
        print(f"\nError: {e}")
        print("   For Anthropic: set ANTHROPIC_API_KEY in .env.\n")
        sys.exit(1)

    print("Ready. Ask me anything about your study materials.\n")

    while True:
        try:
            user_input = input("You: ").strip()

            if not user_input:
                continue

            cmd = user_input.lower()

            if cmd in ["/quit", "/exit", "quit", "exit"]:
                print("\nGoodbye.\n")
                break

            elif cmd == "/help":
                print_help()

            elif cmd == "/ingest":
                run_ingest()

            elif cmd == "/reset":
                tutor.reset_history()
                print("\nConversation history cleared.\n")

            elif cmd == "/stats":
                show_stats(tutor)

            elif cmd == "/sources":
                show_sources(tutor)

            else:
                print("\nThinking...\n")
                answer, sources = tutor.ask(user_input)

                print(f"Tutor: {answer}")
                if sources:
                    print(f"\nBased on: {', '.join(sources)}\n")
                else:
                    print()

        except KeyboardInterrupt:
            print("\n\nGoodbye.\n")
            break

        except Exception as e:
            print(f"\nError: {e}")
            print("   Check logs/tutor.log for details.\n")


# ---------------------------------------------------------------------------
#  CLI Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None

    if arg == "ingest":
        print_banner()
        run_ingest()

    elif arg == "stats":
        show_stats()

    elif arg == "reset":
        reset_db()

    elif arg == "mcp":
        from mcp_server import main as mcp_main

        mcp_main()

    elif arg == "serve":
        import uvicorn

        _root = Path(__file__).resolve().parent
        os.chdir(_root)
        host = os.environ.get("HOST", "127.0.0.1")
        port = int(os.environ.get("PORT", "8010"))
        uvicorn.run("api_server:app", host=host, port=port, reload=False)

    elif arg is None:
        print_banner()
        run_agent()

    else:
        print(f"\nUnknown command: '{arg}'")
        print("Usage: python main.py [ingest | stats | reset | mcp | serve]\n")
        sys.exit(1)
