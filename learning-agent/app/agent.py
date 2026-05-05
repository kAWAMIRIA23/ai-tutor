"""
agent.py
--------
The brain of your AI Tutor.

How it works (RAG - Retrieval-Augmented Generation):
  1. You ask a question
  2. The agent embeds your question into a vector
  3. Searches the DB for the most relevant chunks from your study materials
  4. Passes those chunks + your question to the configured LLM (e.g. Ollama or Anthropic)
  5. The model answers using YOUR materials as context

This means the tutor is grounded in what YOU are studying.
"""

import os
import sys
import logging
from pathlib import Path

from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from db_models import get_chroma_client, get_or_create_collection, load_config, get_db_stats
from llm import complete_tutor_chat
from rag import build_rag_prompt, retrieve_context

load_dotenv()


# -----------------------------------------
#  Logging
# -----------------------------------------

def setup_logging(config):
    log_path = config["logging"]["path"]
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    # Under MCP stdio, avoid StreamHandler so libraries do not clutter the host process stderr.
    handlers: list[logging.Handler] = [logging.FileHandler(log_path)]
    if os.environ.get("LEARNING_AGENT_MCP") != "1":
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=getattr(logging, config["logging"]["level"]),
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=handlers,
        force=True,
    )
    return logging.getLogger(__name__)


# -----------------------------------------
#  Tutor Agent Class
# -----------------------------------------

class TutorAgent:
    def __init__(self):
        self.config = load_config()
        self.logger = setup_logging(self.config)

        # -- Load local embedding model --
        self.logger.info("Loading embedding model...")
        self.embed_model = SentenceTransformer(self.config["embeddings"]["model"])
        self.logger.info("Embedding model ready.")

        # -- Connect to ChromaDB --
        self.db_client = get_chroma_client(self.config)
        self.collection = get_or_create_collection(self.db_client, self.config)

        # -- Validate DB has content --
        stats = get_db_stats(self.collection)
        if stats["total_chunks"] == 0:
            self.logger.warning(
                "Database is empty. Run '/ingest' or: python main.py ingest"
            )
        else:
            self.logger.info(
                f"DB ready: {stats['total_chunks']} chunks from "
                f"{stats['source_count']} source(s): {stats['unique_sources']}"
            )

        # -- LLM (Ollama or Anthropic; see configs/config.yaml model.provider) --
        self.model_name = self.config["model"]["name"]
        self.system_prompt = self.config["tutor"]["system_prompt"]
        provider = str(self.config["model"].get("provider", "anthropic")).lower().strip()
        if provider == "anthropic":
            from llm.anthropic_client import create_anthropic_client

            create_anthropic_client()  # fail fast if ANTHROPIC_API_KEY is missing

        # -- Conversation history (multi-turn) --
        # Stores {"role": "user"/"assistant", "content": "..."} dicts
        self.history = []

    def ask(self, question: str) -> tuple[str, list[str]]:
        """
        Ask the tutor a question.
        Returns (answer_text, list_of_source_files_used).
        """
        if self.collection.count() == 0:
            return (
                "I don't have any study materials loaded yet.\n"
                "Please run '/ingest' first to load your documents.",
                []
            )

        # -- Retrieve relevant context --
        context_items = retrieve_context(
            question, self.collection, self.embed_model, n_results=5
        )

        # -- Build RAG prompt --
        rag_prompt = build_rag_prompt(question, context_items)

        # -- Add to conversation history --
        # We store the RAG prompt as the user turn so the LLM has retrieval context
        self.history.append({"role": "user", "content": rag_prompt})

        answer = complete_tutor_chat(
            self.config,
            system=self.system_prompt,
            messages=self.history,
        )

        # -- Store assistant response in history --
        self.history.append({"role": "assistant", "content": answer})

        # -- Trim history to last 10 turns (20 messages) to stay within context limits --
        if len(self.history) > 20:
            self.history = self.history[-20:]

        # -- Collect unique sources used --
        sources = list(dict.fromkeys([item["source"] for item in context_items]))

        self.logger.info(f"Q: {question[:60]}...")
        self.logger.info(f"Sources: {sources}")

        return answer, sources

    def reset_history(self):
        """Clear the conversation history to start fresh."""
        self.history = []

    def get_stats(self) -> dict:
        """Return current agent stats."""
        db_stats = get_db_stats(self.collection)
        return {
            **db_stats,
            "conversation_turns": len(self.history) // 2
        }
