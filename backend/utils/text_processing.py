"""Text normalization and word-based chunking."""

from __future__ import annotations

import re
from typing import Iterator


def normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_by_words(
    text: str,
    chunk_size: int = 500,
    overlap: int = 50,
) -> Iterator[tuple[int, str]]:
    """Yield (chunk_index, chunk_text) using overlapping word windows."""
    words = text.split()
    if not words:
        return
    if overlap >= chunk_size:
        overlap = max(0, chunk_size // 4)

    start = 0
    idx = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if chunk.strip():
            yield idx, chunk
            idx += 1
        if end >= len(words):
            break
        start += chunk_size - overlap
