'''import os
from pathlib import Path
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import FAISS

# Paths
BASE_DIR = Path(__file__).parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
MODELS_DIR = BASE_DIR / "data" / "models"

def ingest_documents(model_name="llama3"):
    print(f"Loading PDFs from {RAW_DATA_DIR}...")
    # Load all PDFs from the raw data directory
    loader = PyPDFDirectoryLoader(str(RAW_DATA_DIR))
    documents = loader.load()

    if not documents:
        print("No documents found in the raw data directory. Add some PDFs to test!")
        return

    print(f"Loaded {len(documents)} document pages.")

    # Split text into manageable chunks
    print("Chunking documents...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Created {len(chunks)} chunks.")

    # Generate embeddings and store in FAISS
    # Note: Ensure Ollama is running and has the model pulled (e.g., `ollama run llama3`)
    print(f"Generating embeddings using Ollama model: {model_name}...")
    embeddings = OllamaEmbeddings(model=model_name)
    
    print("Building FAISS index...")
    vectorstore = FAISS.from_documents(chunks, embeddings)
    
    # Save the index
    index_path = str(MODELS_DIR / "faiss_index")
    vectorstore.save_local(index_path)
    print(f"FAISS index saved successfully to {index_path} 🚀")

if __name__ == "__main__":
    # Ensure models directory exists
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    # Start ingestion
    ingest_documents()
'''

"""
ingest.py
---------
Ingestion pipeline for your study materials.

How it works:
  1. Reads files from data/raw/ (.pdf, .txt, .md)
  2. Splits them into overlapping chunks
  3. Creates vector embeddings using a local sentence-transformer model
  4. Stores everything in ChromaDB (locally on your disk)

Run once (or whenever you add new files):
  python main.py ingest
"""

import os
import sys
import logging
import hashlib
from pathlib import Path

# Local sentence-transformers (runs 100% offline after first download)
from sentence_transformers import SentenceTransformer
import pypdf

# Add parent to path so we can import db_models
sys.path.insert(0, str(Path(__file__).parent))
from db_models import get_chroma_client, get_or_create_collection, load_config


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
#  File Loaders
# ─────────────────────────────────────────

def load_pdf(file_path: Path) -> str:
    """Extract all text from a PDF file."""
    text = ""
    with open(file_path, "rb") as f:
        reader = pypdf.PdfReader(f)
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text += f"\n[Page {page_num + 1}]\n{page_text}\n"
    return text


def load_text(file_path: Path) -> str:
    """Load plain text (.txt or .md) file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def load_file(file_path: Path) -> str:
    """Route to the correct loader based on file extension."""
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return load_pdf(file_path)
    elif suffix in [".txt", ".md"]:
        return load_text(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


# ─────────────────────────────────────────
#  Text Chunking
# ─────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """
    Split text into overlapping word-based chunks.
    Overlap ensures context isn't lost at chunk boundaries.
    """
    words = text.split()
    if not words:
        return []

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk)
        if end == len(words):
            break
        start += chunk_size - overlap

    return chunks


# ─────────────────────────────────────────
#  File Hashing (skip duplicates)
# ─────────────────────────────────────────

def get_file_hash(file_path: Path) -> str:
    """MD5 hash of file — used to detect if it's already been ingested."""
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


# ─────────────────────────────────────────
#  Main Ingestion Function
# ─────────────────────────────────────────

def ingest_documents(config=None):
    """
    Main function — scans raw/ folder and ingests all supported files.
    Skips files already in the database (based on file hash).
    """
    if config is None:
        config = load_config()

    logger = setup_logging(config)
    logger.info("=" * 50)
    logger.info("Starting document ingestion...")

    # ── Load local embedding model ──
    embed_model_name = config["embeddings"]["model"]
    logger.info(f"Loading embedding model: {embed_model_name}")
    logger.info("(First run will download ~90MB — subsequent runs are instant)")
    embed_model = SentenceTransformer(embed_model_name)
    logger.info("Embedding model ready ✓")

    # ── Connect to ChromaDB ──
    client = get_chroma_client(config)
    collection = get_or_create_collection(client, config)

    # ── Setup paths ──
    raw_path = Path(config["data"]["raw_path"])
    processed_path = Path(config["data"]["processed_path"])
    supported_formats = config["data"]["supported_formats"]
    chunk_size = config["embeddings"]["chunk_size"]
    overlap = config["embeddings"]["chunk_overlap"]

    os.makedirs(processed_path, exist_ok=True)

    # ── Find files ──
    files = [f for f in raw_path.rglob("*") if f.suffix.lower() in supported_formats]

    if not files:
        logger.warning(f"No supported files found in {raw_path}")
        logger.warning(f"Supported formats: {supported_formats}")
        logger.warning("Drop your PDFs, .txt or .md files into data/raw/ and try again.")
        return 0

    logger.info(f"Found {len(files)} file(s) to process")

    total_new_chunks = 0
    skipped = 0
    processed = 0

    for file_path in files:
        logger.info(f"\nProcessing: {file_path.name}")
        file_hash = get_file_hash(file_path)

        # ── Skip already-ingested files ──
        existing = collection.get(where={"file_hash": file_hash})
        if existing["ids"]:
            logger.info(f"  ⏭  Skipping '{file_path.name}' (already in database)")
            skipped += 1
            continue

        # ── Load content ──
        try:
            text = load_file(file_path)
        except Exception as e:
            logger.error(f"  ❌ Failed to read {file_path.name}: {e}")
            continue

        if not text.strip():
            logger.warning(f"  ⚠️  Empty content in {file_path.name}, skipping.")
            continue

        # ── Chunk ──
        chunks = chunk_text(text, chunk_size, overlap)
        logger.info(f"  → {len(chunks)} chunks created")

        if not chunks:
            continue

        # ── Embed ──
        logger.info(f"  → Generating embeddings...")
        embeddings = embed_model.encode(chunks, show_progress_bar=False).tolist()

        # ── Store in ChromaDB ──
        ids = [f"{file_hash}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "source": file_path.name,
                "file_hash": file_hash,
                "chunk_index": i,
                "total_chunks": len(chunks)
            }
            for i in range(len(chunks))
        ]

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )

        total_new_chunks += len(chunks)
        processed += 1
        logger.info(f"  ✅ Ingested '{file_path.name}'")

    # ── Summary ──
    logger.info("\n" + "=" * 50)
    logger.info(f"Ingestion complete!")
    logger.info(f"  Files processed  : {processed}")
    logger.info(f"  Files skipped    : {skipped}")
    logger.info(f"  New chunks added : {total_new_chunks}")
    logger.info(f"  Total in DB      : {collection.count()}")
    logger.info("=" * 50)

    return total_new_chunks


if __name__ == "__main__":
    ingest_documents()
