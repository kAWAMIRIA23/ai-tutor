'''from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
DB_DIR = BASE_DIR / "db"
DB_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DB_DIR / "tutor.db"

engine = create_engine(f"sqlite:///{DB_PATH}")
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    role = Column(String, index=True) # 'user' or 'tutor'
    content = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)

# Create all tables
Base.metadata.create_all(bind=engine)
'''
"""
db_models.py
------------
Handles all database setup and operations using ChromaDB (local vector store).
This is where your study material chunks are stored and retrieved from.
"""

import os
import yaml
import chromadb
from chromadb.config import Settings
from pathlib import Path


def load_config():
    """Load the YAML config file from the configs/ directory."""
    config_path = Path(__file__).parent.parent / "configs" / "config.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found at: {config_path}")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def get_chroma_client(config=None):
    """
    Create and return a persistent ChromaDB client.
    Data is saved to disk so it survives restarts.
    """
    if config is None:
        config = load_config()

    db_path = config["database"]["path"]
    os.makedirs(db_path, exist_ok=True)

    client = chromadb.PersistentClient(
        path=db_path,
        settings=Settings(anonymized_telemetry=False)
    )
    return client


def get_or_create_collection(client, config=None):
    """
    Get existing collection or create a new one.
    Uses cosine similarity for semantic search.
    """
    if config is None:
        config = load_config()

    collection_name = config["database"]["collection"]
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )
    return collection


def get_db_stats(collection):
    """Return useful stats about what's stored in the DB."""
    count = collection.count()

    sources = set()
    if count > 0:
        all_items = collection.get(include=["metadatas"])
        for meta in all_items.get("metadatas", []):
            if meta and "source" in meta:
                sources.add(meta["source"])

    return {
        "total_chunks": count,
        "collection_name": collection.name,
        "unique_sources": list(sources),
        "source_count": len(sources)
    }


def delete_source(collection, filename):
    """Remove all chunks belonging to a specific file."""
    results = collection.get(where={"source": filename})
    if results["ids"]:
        collection.delete(ids=results["ids"])
        return len(results["ids"])
    return 0


def reset_collection(client, config=None):
    """⚠️  Wipe the entire collection. Use with caution."""
    if config is None:
        config = load_config()
    collection_name = config["database"]["collection"]
    client.delete_collection(collection_name)
    return get_or_create_collection(client, config)
