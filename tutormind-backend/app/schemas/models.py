"""Pydantic API models."""

from enum import Enum

from pydantic import BaseModel, Field


class Intent(str, Enum):
    rag = "rag"
    general = "general"
    mcp = "mcp"
    unclear = "unclear"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="User message")
    session_id: str | None = Field(default=None, description="Existing session; omit to create one")


class ChatResponse(BaseModel):
    reply: str
    session_id: str
    intent: Intent
    sources: list[str] = Field(default_factory=list)
