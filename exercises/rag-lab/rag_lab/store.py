"""A vector store in about 30 lines of numpy, so there is no magic.

Real vector databases (Qdrant, Chroma, pgvector) add an index so search stays fast with
millions of vectors, plus filtering, persistence and updates. The idea is the same.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Hit:
    """One search result."""

    score: float
    text: str
    payload: dict


class NumpyStore:
    """Keeps a matrix of unit vectors, the text of each chunk and a metadata dict per chunk."""

    def __init__(self) -> None:
        self.vectors = np.empty((0, 0), dtype=np.float32)
        self.texts: list[str] = []
        self.payloads: list[dict] = []

    def add(self, vectors: np.ndarray, texts: list[str], payloads: list[dict]) -> None:
        """Append vectors with their text and metadata."""
        self.vectors = vectors if self.vectors.size == 0 else np.vstack([self.vectors, vectors])
        self.texts.extend(texts)
        self.payloads.extend(payloads)

    def __len__(self) -> int:
        return len(self.texts)

    def search(self, query_vector: np.ndarray, k: int = 5, where: dict | None = None) -> list[Hit]:
        """The ``k`` most similar chunks.

        ``where={"doc_type": "contracts"}`` keeps only matching chunks.

        Because every vector has length 1, the dot product *is* the cosine similarity.
        """
        scores = self.vectors @ query_vector
        if where:
            allowed = np.array(
                [all(p.get(key) == value for key, value in where.items()) for p in self.payloads]
            )
            scores = np.where(allowed, scores, -np.inf)
        order = np.argsort(-scores)[:k]
        return [
            Hit(float(scores[i]), self.texts[i], self.payloads[i])
            for i in order
            if np.isfinite(scores[i])
        ]
