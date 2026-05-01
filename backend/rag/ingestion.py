"""Load documents into normalized text chunks."""

from __future__ import annotations

import io
from pathlib import Path
from typing import BinaryIO

import pypdf
from docx import Document as DocxDocument
from pydantic import BaseModel, Field

from utils.config import Settings, get_settings
from utils.text_processing import chunk_by_words, normalize_whitespace


class DocumentChunk(BaseModel):
    text: str
    source: str
    topic: str | None = None
    difficulty: str | None = None
    chunk_index: int = Field(..., ge=0)


def _pdf_text(stream: BinaryIO) -> str:
    reader = pypdf.PdfReader(stream)
    parts: list[str] = []
    for i, page in enumerate(reader.pages):
        t = page.extract_text() or ""
        parts.append(f"\n[Page {i + 1}]\n{t}")
    return "\n".join(parts)


def _docx_text(stream: BinaryIO) -> str:
    doc = DocxDocument(stream)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(filename: str, data: bytes) -> str:
    name = filename.lower()
    bio = io.BytesIO(data)
    if name.endswith(".pdf"):
        return _pdf_text(bio)
    if name.endswith(".docx"):
        return _docx_text(bio)
    if name.endswith((".txt", ".md")):
        return data.decode("utf-8", errors="replace")
    raise ValueError(f"Unsupported format: {filename}")


def ingest_bytes(
    filename: str,
    data: bytes,
    *,
    topic: str | None = None,
    difficulty: str | None = None,
    settings: Settings | None = None,
) -> list[DocumentChunk]:
    settings = settings or get_settings()
    raw = extract_text(filename, data)
    raw = normalize_whitespace(raw)
    base = Path(filename).name
    chunks: list[DocumentChunk] = []
    for idx, chunk in chunk_by_words(
        raw,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    ):
        chunks.append(
            DocumentChunk(
                text=chunk,
                source=base,
                topic=topic,
                difficulty=difficulty,
                chunk_index=idx,
            )
        )
    return chunks
