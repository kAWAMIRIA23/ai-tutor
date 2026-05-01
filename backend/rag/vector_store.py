"""FAISS vector store with JSON sidecar for chunk payloads."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import faiss
import numpy as np

from utils.config import Settings, get_settings


def _l2_normalize(vecs: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms


class FaissVectorStore:
    """IndexFlatIP over L2-normalized vectors (cosine similarity via inner product)."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._dir = Path(self._settings.faiss_dir)
        self._index_path = self._dir / self._settings.faiss_index_name
        self._meta_path = self._dir / self._settings.faiss_meta_name
        self._index: faiss.Index | None = None
        self._metadata: list[dict[str, Any]] = []
        self._dim: int | None = None

    def _ensure_loaded(self) -> None:
        if self._index is not None:
            return
        self._dir.mkdir(parents=True, exist_ok=True)
        if self._index_path.exists() and self._meta_path.exists():
            self._index = faiss.read_index(str(self._index_path))
            self._metadata = json.loads(self._meta_path.read_text(encoding="utf-8"))
            self._dim = self._index.d
        else:
            self._index = None
            self._metadata = []
            self._dim = None

    @property
    def count(self) -> int:
        self._ensure_loaded()
        if self._index is None:
            return 0
        return int(self._index.ntotal)

    def load(self) -> None:
        self._ensure_loaded()

    def add(self, embeddings: list[list[float]], payloads: list[dict[str, Any]]) -> None:
        if len(embeddings) != len(payloads):
            raise ValueError("embeddings and payloads length mismatch")
        if not embeddings:
            return
        mat = np.array(embeddings, dtype=np.float32)
        _l2_normalize(mat)
        d = mat.shape[1]
        self._ensure_loaded()
        if self._index is None:
            self._index = faiss.IndexFlatIP(d)
            self._dim = d
        elif self._dim != d:
            raise ValueError(f"Embedding dim mismatch: store has {self._dim}, got {d}")
        self._index.add(mat)
        self._metadata.extend(payloads)

    def search(self, query_embedding: list[float], k: int) -> list[tuple[int, float, dict[str, Any]]]:
        self._ensure_loaded()
        if self._index is None or self._index.ntotal == 0:
            return []
        k = min(k, self._index.ntotal)
        q = np.array([query_embedding], dtype=np.float32)
        _l2_normalize(q)
        scores, indices = self._index.search(q, k)
        out: list[tuple[int, float, dict[str, Any]]] = []
        for rank in range(k):
            idx = int(indices[0][rank])
            score = float(scores[0][rank])
            meta = dict(self._metadata[idx]) if 0 <= idx < len(self._metadata) else {}
            out.append((idx, score, meta))
        return out

    def save(self) -> None:
        self._ensure_loaded()
        self._dir.mkdir(parents=True, exist_ok=True)
        if self._index is None:
            return
        faiss.write_index(self._index, str(self._index_path))
        self._meta_path.write_text(json.dumps(self._metadata, ensure_ascii=False, indent=2), encoding="utf-8")
