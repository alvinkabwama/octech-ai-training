"""Finding the right chunks: dense (vectors), sparse (keywords), hybrid, and reranking."""

from __future__ import annotations

import numpy as np

from rag_lab.store import Hit, NumpyStore


def dense_search(
    query: str, embedder, store: NumpyStore, k: int = 5, where: dict | None = None
) -> list[Hit]:
    """Embed the question and return the ``k`` nearest chunks."""
    return store.search(embedder.encode_query(query), k=k, where=where)


class KeywordIndex:
    """BM25 keyword search: "which chunks contain these words, weighted by rarity"."""

    def __init__(self, texts: list[str]) -> None:
        import bm25s
        import Stemmer

        self._bm25s = bm25s
        self._stemmer = Stemmer.Stemmer("english")
        self._size = len(texts)
        tokens = bm25s.tokenize(texts, stopwords="en", stemmer=self._stemmer, show_progress=False)
        self._index = bm25s.BM25()
        self._index.index(tokens, show_progress=False)

    def search(self, query: str, k: int = 10) -> list[tuple[int, float]]:
        """``(chunk_number, score)`` pairs, best first."""
        tokens = self._bm25s.tokenize(
            [query], stopwords="en", stemmer=self._stemmer, show_progress=False
        )
        ids, scores = self._index.retrieve(tokens, k=min(k, self._size), show_progress=False)
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0], strict=True)]


def reciprocal_rank_fusion(rankings: list[list[int]], k: int = 60) -> list[tuple[int, float]]:
    """Merge several ranked lists of chunk numbers into one.

    Each list gives a chunk ``1 / (k + rank)`` points; chunks that rank well in several lists
    win. Unlike averaging scores, it needs no score scaling, because only the *order* matters.
    """
    points: dict[int, float] = {}
    for ranking in rankings:
        for rank, chunk_number in enumerate(ranking, start=1):
            points[chunk_number] = points.get(chunk_number, 0.0) + 1.0 / (k + rank)
    return sorted(points.items(), key=lambda item: item[1], reverse=True)


def min_max(values: list[float]) -> list[float]:
    """Rescale scores to the range 0 to 1 so two different scoring systems can be averaged."""
    low, high = min(values), max(values)
    if high == low:
        return [1.0 for _ in values]
    return [(v - low) / (high - low) for v in values]


class OverlapReranker:
    """Stand-in reranker: share of question words found in the chunk. NOT a cross-encoder."""

    name = "offline-word-overlap"
    is_stand_in = True

    def score(self, query: str, texts: list[str]) -> np.ndarray:
        words = {w for w in query.lower().split() if len(w) > 3}
        return np.array([sum(w in t.lower() for w in words) / max(len(words), 1) for t in texts])


class CrossEncoderReranker:
    """A Hugging Face cross-encoder: reads the question and one chunk *together*."""

    name = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    is_stand_in = False

    def __init__(self) -> None:
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(self.name)

    def score(self, query: str, texts: list[str]) -> np.ndarray:
        return np.asarray(self._model.predict([[query, t] for t in texts]))


def get_reranker(spec: str = "cross-encoder"):
    """``cross-encoder`` (real, downloads once) or ``offline`` (a stand-in for run checks)."""
    return OverlapReranker() if spec == "offline" else CrossEncoderReranker()


class HybridRetriever:
    """Dense + keyword search merged with reciprocal rank fusion, optionally reranked.

    One object, four modes.

    ``mode``: ``dense`` (vectors only), ``bm25`` (keywords only), ``rrf`` (both, merged) or
    ``rerank`` (both, merged, then the top ``pool`` re-scored by a cross-encoder).
    """

    def __init__(
        self, chunk_texts: list[str], chunk_vectors: np.ndarray, embedder, reranker=None
    ) -> None:
        self.texts = chunk_texts
        self.vectors = chunk_vectors
        self.embedder = embedder
        self.reranker = reranker
        self.keywords = KeywordIndex(chunk_texts)

    def indices(self, question: str, k: int = 5, mode: str = "dense", pool: int = 20) -> list[int]:
        """The chunk numbers for the best ``k`` chunks."""
        dense = [
            int(i)
            for i in np.argsort(-(self.vectors @ self.embedder.encode_query(question)))[:pool]
        ]
        if mode == "dense":
            return dense[:k]
        sparse = [i for i, _ in self.keywords.search(question, k=pool)]
        if mode == "bm25":
            return sparse[:k]
        fused = [i for i, _ in reciprocal_rank_fusion([dense, sparse])][:pool]
        if mode == "rrf" or self.reranker is None:
            return fused[:k]
        scores = self.reranker.score(question, [self.texts[i] for i in fused])
        return [fused[j] for j in np.argsort(-scores)[:k]]

    def retrieve(self, question: str, k: int = 5, mode: str = "dense") -> list[str]:
        """Texts of the best ``k`` chunks (what ``evaluate_retrieval`` expects)."""
        return [self.texts[i] for i in self.indices(question, k=k, mode=mode)]
