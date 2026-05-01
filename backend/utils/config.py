"""Environment-driven settings (100% local; Ollama only)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = Field(default="TutorMind Local")

    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_chat_model: str = Field(default="llama3")
    ollama_embed_model: str = Field(default="nomic-embed-text")

    http_timeout_seconds: float = Field(default=120.0)

    # RAG
    chunk_size: int = Field(default=500, description="Words per chunk")
    chunk_overlap: int = Field(default=50)
    rag_top_k: int = Field(default=5)

    faiss_dir: Path = Field(default=_BACKEND_ROOT / "data" / "faiss")
    faiss_index_name: str = Field(default="tutor.index")
    faiss_meta_name: str = Field(default="metadata.json")

    uploads_dir: Path = Field(default=_BACKEND_ROOT / "data" / "uploads")

    # Memory
    short_term_max_messages: int = Field(default=40)
    memory_file: Path = Field(default=_BACKEND_ROOT / "data" / "memory.json")

    # Tutor
    tutor_system_prompt: str = Field(
        default=(
            "You are a patient, encouraging AI tutor. Break concepts into clear steps: "
            "1) simple explanation, 2) deeper detail, 3) a concrete example when helpful. "
            "Ask short follow-up questions to check understanding (Socratic style). "
            "When you use provided context from the learner's materials, cite the source filename "
            "in parentheses, e.g. (source: notes.pdf). "
            "Adapt depth to the learner's level when they specify beginner vs advanced. "
            "Do not invent citations; only cite files that appear in the context."
        )
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
