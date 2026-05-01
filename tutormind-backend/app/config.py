"""Environment-driven settings."""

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

    app_name: str = "TutorMind"
    debug: bool = Field(default=False, description="Extra logging")

    chroma_path: Path = Field(
        default=_BACKEND_ROOT / "data" / "chroma",
        description="Persistent Chroma directory",
    )
    chroma_collection: str = Field(default="tutor_knowledge")

    embedding_model: str = Field(default="all-MiniLM-L6-v2")

    ollama_base_url: str = Field(default="http://127.0.0.1:11434")
    ollama_model: str = Field(default="llama3")

    rag_top_k: int = Field(default=5)

    session_ttl_seconds: int = Field(default=3600, description="Session expiry for in-memory store")

    # Optional MCP: command + args JSON string or leave empty to disable
    mcp_enabled: bool = Field(default=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def reset_settings_cache() -> None:
    get_settings.cache_clear()
