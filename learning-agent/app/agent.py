'''import os
from pathlib import Path
from rich.console import Console
from rich.markdown import Markdown
from langchain_community.llms import Ollama
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from app.db_models import SessionLocal, ChatMessage

BASE_DIR = Path(__file__).parent.parent
MODELS_DIR = BASE_DIR / "data" / "models"
INDEX_PATH = str(MODELS_DIR / "faiss_index")

console = Console()

def get_tutor_chain(model_name="llama3"):
    # Initialize the LLM (Ollama)
    try:
        llm = Ollama(model=model_name)
    except Exception as e:
        console.print(f"[red]Failed to initialize Ollama: {e}[/red]")
        return None
    
    # Load the vector store
    if not os.path.exists(INDEX_PATH):
        console.print(f"[red]Warning: FAISS index not found at {INDEX_PATH}. The tutor will only use its general knowledge.[/red]")
        retriever = None
    else:
        embeddings = OllamaEmbeddings(model=model_name)
        vectorstore = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)
        retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

    # Define the system prompt for the tutor
    system_prompt = (
        "You are an expert AI Tutor. Your goal is to help the user learn based on the provided context materials. "
        "Explain concepts clearly, ask guiding questions to check their understanding, and be encouraging. "
        "If the answer is not in the context, use your general knowledge but mention that it wasn't in the provided materials.\n\n"
        "Context:\n{context}"
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{input}"),
    ])

    if retriever:
        # Create the retrieval chain
        question_answer_chain = create_stuff_documents_chain(llm, prompt)
        chain = create_retrieval_chain(retriever, question_answer_chain)
    else:
        # Fallback to a standard LLM chain without retrieval
        # Create a simple chain that mimics the output structure of the retrieval chain
        from langchain_core.runnables import RunnableLambda
        
        prompt_no_context = ChatPromptTemplate.from_messages([
            ("system", "You are an expert AI Tutor. Explain concepts clearly, ask guiding questions, and be encouraging."),
            ("human", "{input}"),
        ])
        
        base_chain = prompt_no_context | llm
        
        # Wrap it so the output is consistent with the retrieval chain (dict with 'answer')
        def format_output(result):
            return {"answer": result}
            
        chain = base_chain | RunnableLambda(format_output)
        
    return chain

def save_message(role: str, content: str):
    db = SessionLocal()
    msg = ChatMessage(role=role, content=content)
    db.add(msg)
    db.commit()
    db.close()

def start_chat():
    console.print("[bold green]Welcome to your AI Tutor CLI![/bold green]")
    chain = get_tutor_chain()
    
    if not chain:
        console.print("[bold red]Failed to initialize the tutor chain.[/bold red]")
        return
        
    console.print("Type 'quit' or 'exit' to end the session.\n")
    
    while True:
        try:
            user_input = console.input("[bold blue]You:[/bold blue] ")
            if user_input.lower() in ['quit', 'exit']:
                break
            
            # Save user message to DB
            save_message("user", user_input)
            
            with console.status("[bold cyan]Tutor is thinking...[/bold cyan]", spinner="dots"):
                response = chain.invoke({"input": user_input})
                answer = response["answer"]
            
            # Save tutor message to DB
            save_message("tutor", answer)
            
            # Print response using rich Markdown formatting
            console.print("\n[bold magenta]Tutor:[/bold magenta]")
            console.print(Markdown(answer))
            console.print("\n" + "-"*50 + "\n")
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[bold red]An error occurred: {e}[/bold red]")

if __name__ == "__main__":
    start_chat() '''

"""
agent.py
--------
The brain of your AI Tutor.

How it works (RAG — Retrieval-Augmented Generation):
  1. You ask a question
  2. The agent embeds your question into a vector
  3. Searches the DB for the most relevant chunks from your study materials
  4. Passes those chunks + your question to Claude
  5. Claude answers using YOUR materials as context

This means the tutor is grounded in what YOU are studying.
"""

import os
import sys
import logging
from pathlib import Path

from sentence_transformers import SentenceTransformer
import anthropic
from dotenv import load_dotenv

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from db_models import get_chroma_client, get_or_create_collection, load_config, get_db_stats

load_dotenv()


# ─────────────────────────────────────────
#  Logging
# ─────────────────────────────────────────

def setup_logging(config):
    log_path = config["logging"]["path"]
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, config["logging"]["level"]),
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_path),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)


# ─────────────────────────────────────────
#  Retrieval
# ─────────────────────────────────────────

def retrieve_context(query: str, collection, embed_model, n_results: int = 5) -> list[dict]:
    """
    Embed the query and fetch the most semantically relevant
    chunks from ChromaDB.
    """
    query_embedding = embed_model.encode([query]).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"]
    )

    context_items = []
    for chunk, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        context_items.append({
            "text": chunk,
            "source": meta.get("source", "unknown"),
            "relevance_score": round(1 - dist, 3),   # 1.0 = perfect match
            "chunk_index": meta.get("chunk_index", 0)
        })

    # Sort by relevance descending
    context_items.sort(key=lambda x: x["relevance_score"], reverse=True)
    return context_items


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

    context_str = "\n\n" + "─" * 40 + "\n\n".join(context_blocks)

    return f"""Here are relevant excerpts from the student's study materials:

{context_str}

{'─' * 40}

Student's question: {question}

Please answer based on the excerpts above. If the answer isn't clearly covered, say so and offer general educational guidance."""


# ─────────────────────────────────────────
#  Tutor Agent Class
# ─────────────────────────────────────────

class TutorAgent:
    def __init__(self):
        self.config = load_config()
        self.logger = setup_logging(self.config)

        # ── Load local embedding model ──
        self.logger.info("Loading embedding model...")
        self.embed_model = SentenceTransformer(self.config["embeddings"]["model"])
        self.logger.info("Embedding model ready ✓")

        # ── Connect to ChromaDB ──
        self.db_client = get_chroma_client(self.config)
        self.collection = get_or_create_collection(self.db_client, self.config)

        # ── Validate DB has content ──
        stats = get_db_stats(self.collection)
        if stats["total_chunks"] == 0:
            self.logger.warning(
                "⚠️  Database is empty! Run '/ingest' or: python main.py ingest"
            )
        else:
            self.logger.info(
                f"DB ready: {stats['total_chunks']} chunks from "
                f"{stats['source_count']} source(s): {stats['unique_sources']}"
            )

        # ── Setup Anthropic client ──
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY not found. Please set it in your .env file."
            )
        self.anthropic_client = anthropic.Anthropic(api_key=api_key)
        self.model_name = self.config["model"]["name"]
        self.max_tokens = self.config["model"]["max_tokens"]
        self.system_prompt = self.config["tutor"]["system_prompt"]

        # ── Conversation history (multi-turn) ──
        # Stores {"role": "user"/"assistant", "content": "..."} dicts
        self.history = []

    def ask(self, question: str) -> tuple[str, list[str]]:
        """
        Ask the tutor a question.
        Returns (answer_text, list_of_source_files_used).
        """
        if self.collection.count() == 0:
            return (
                "⚠️  I don't have any study materials loaded yet.\n"
                "Please run '/ingest' first to load your documents.",
                []
            )

        # ── Retrieve relevant context ──
        context_items = retrieve_context(
            question, self.collection, self.embed_model, n_results=5
        )

        # ── Build RAG prompt ──
        rag_prompt = build_rag_prompt(question, context_items)

        # ── Add to conversation history ──
        # We store the RAG prompt as the user turn so Claude has context
        self.history.append({"role": "user", "content": rag_prompt})

        # ── Call Claude ──
        response = self.anthropic_client.messages.create(
            model=self.model_name,
            max_tokens=self.max_tokens,
            system=self.system_prompt,
            messages=self.history
        )

        answer = response.content[0].text

        # ── Store assistant response in history ──
        self.history.append({"role": "assistant", "content": answer})

        # ── Trim history to last 10 turns (20 messages) to stay within context limits ──
        if len(self.history) > 20:
            self.history = self.history[-20:]

        # ── Collect unique sources used ──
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
