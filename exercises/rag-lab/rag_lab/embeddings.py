"""Turn text into vectors. One interface, several free providers.

Pick one with ``get_embedder("minilm")`` or set the ``RAG_EMBEDDER`` environment variable:

==================  ====================================================  ===========
spec                what it is                                            needs
==================  ====================================================  ===========
``minilm``          Hugging Face ``all-MiniLM-L6-v2`` (384 numbers)       download, local
``bge-small``       Hugging Face ``BAAI/bge-small-en-v1.5`` (384)         download, local
``openrouter:ID``   an OpenRouter embedding model, e.g. a ``:free`` one   OPENROUTER_API_KEY
``offline``         TF-IDF + SVD stand-in. NOT a neural model             nothing
``hash``            hashed word counts, for tests only                    nothing
==================  ====================================================  ===========

Every embedder returns **unit-length** vectors, so cosine similarity is a plain dot product.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Protocol

import numpy as np

from rag_lab import CACHE_DIR


class Embedder(Protocol):
    """What every embedder offers."""

    name: str
    dim: int
    is_stand_in: bool

    def encode(self, texts: list[str]) -> np.ndarray:
        """Vectors for documents, shape (len(texts), dim), unit length."""

    def encode_query(self, text: str) -> np.ndarray:
        """Vector for one search question, shape (dim,), unit length."""

    def describe(self) -> str:
        """One line saying which model this is (printed at the top of notebooks)."""


def _normalise(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


class SentenceTransformerEmbedder:
    """A Hugging Face model run on your own machine (free, no key, one-off download)."""

    is_stand_in = False

    def __init__(self, model_id: str, query_prefix: str = "") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise ImportError(
                "sentence-transformers is not installed. "
                "In a cell, run: %pip install -r ../requirements-rag.txt"
            ) from error
        self.name = model_id
        self._query_prefix = query_prefix
        self._model = SentenceTransformer(model_id)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def encode(self, texts: list[str]) -> np.ndarray:
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vectors, dtype=np.float32)

    def encode_query(self, text: str) -> np.ndarray:
        return self.encode([self._query_prefix + text])[0]

    def describe(self) -> str:
        return f"{self.name}: {self.dim} numbers per text, runs on this computer, free"


class OpenRouterEmbedder:
    """An embedding model served by OpenRouter (the ``:free`` ones cost nothing).

    Results are cached on disk, so re-running a notebook does not spend requests.
    """

    is_stand_in = False
    BATCH = 64

    def __init__(self, model_id: str) -> None:
        self.name = f"openrouter:{model_id}"
        self._model = model_id
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        safe = model_id.replace("/", "_").replace(":", "_")
        self._cache_file = CACHE_DIR / f"emb_{safe}.json"
        self._cache: dict[str, list[float]] = (
            json.loads(self._cache_file.read_text()) if self._cache_file.exists() else {}
        )
        probe = self.encode(["dimension probe"])
        self.dim = int(probe.shape[1])

    @staticmethod
    def _key(text: str) -> str:
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def _create(self, client, batch: list[str]):
        """One request, retried a few times when the free tier says "slow down" (HTTP 429)."""
        import time

        import openai

        for attempt in range(4):
            try:
                return client.embeddings.create(model=self._model, input=batch)
            except openai.RateLimitError:
                if attempt == 3:
                    raise
                time.sleep(15 * (attempt + 1))
        raise RuntimeError("unreachable")

    def encode(self, texts: list[str]) -> np.ndarray:
        from rag_lab.llm import get_client

        missing = [t for t in dict.fromkeys(texts) if self._key(t) not in self._cache]
        client = get_client() if missing else None
        for start in range(0, len(missing), self.BATCH):
            batch = missing[start : start + self.BATCH]
            response = self._create(client, batch)
            for text, item in zip(batch, response.data, strict=True):
                self._cache[self._key(text)] = list(item.embedding)
            # saved after every request, so a later failure does not waste the ones already made
            self._cache_file.write_text(json.dumps(self._cache))
        return _normalise(np.array([self._cache[self._key(t)] for t in texts], dtype=np.float32))

    def encode_query(self, text: str) -> np.ndarray:
        return self.encode([text])[0]

    def describe(self) -> str:
        return f"{self.name}: {self.dim} numbers per text, served by OpenRouter"


class OfflineEmbedder:
    """TF-IDF + SVD ("latent semantic analysis"). A stand-in, **not** a neural model.

    It exists so the notebooks and the tests can run with no download and no internet.
    It still places similar texts near each other, but far less well than a real model.
    """

    is_stand_in = True

    def __init__(self, dim: int = 128) -> None:
        from sklearn.decomposition import TruncatedSVD
        from sklearn.feature_extraction.text import TfidfVectorizer

        from rag_lab.corpus import load_documents

        texts = [d.text for d in load_documents()]
        self.name = "offline-tfidf-svd"
        self._tfidf = TfidfVectorizer(
            sublinear_tf=True, stop_words="english", ngram_range=(1, 2), min_df=1
        )
        matrix = self._tfidf.fit_transform(texts)
        self.dim = int(min(dim, matrix.shape[0] - 1, matrix.shape[1] - 1))
        self._svd = TruncatedSVD(n_components=self.dim, random_state=42).fit(matrix)

    def encode(self, texts: list[str]) -> np.ndarray:
        reduced = self._svd.transform(self._tfidf.transform(texts))
        return _normalise(np.asarray(reduced, dtype=np.float32))

    def encode_query(self, text: str) -> np.ndarray:
        return self.encode([text])[0]

    def describe(self) -> str:
        return (
            f"{self.name} ({self.dim} numbers): STAND-IN, not a real neural model. "
            "Fine for checking the notebook runs; results will be weaker than a real model."
        )


class HashEmbedder:
    """Hashed word counts: deterministic, instant, no fitting. For unit tests only."""

    is_stand_in = True

    def __init__(self, dim: int = 256) -> None:
        from sklearn.feature_extraction.text import HashingVectorizer

        self.name = "hash"
        self.dim = dim
        self._vectorizer = HashingVectorizer(
            n_features=dim, alternate_sign=False, norm=None, stop_words="english"
        )

    def encode(self, texts: list[str]) -> np.ndarray:
        return _normalise(self._vectorizer.transform(texts).toarray().astype(np.float32))

    def encode_query(self, text: str) -> np.ndarray:
        return self.encode([text])[0]

    def describe(self) -> str:
        return f"{self.name} ({self.dim} numbers): test stand-in, not a real model"


def get_embedder(spec: str | None = None) -> Embedder:
    """Build an embedder from a short name (see the table at the top of this file)."""
    chosen = (spec or os.environ.get("RAG_EMBEDDER") or "minilm").strip()
    if chosen == "minilm":
        return SentenceTransformerEmbedder("sentence-transformers/all-MiniLM-L6-v2")
    if chosen == "bge-small":
        return SentenceTransformerEmbedder(
            "BAAI/bge-small-en-v1.5",
            query_prefix="Represent this sentence for searching relevant passages: ",
        )
    if chosen.startswith("openrouter:"):
        return OpenRouterEmbedder(chosen.split(":", 1)[1])
    if chosen == "offline":
        return OfflineEmbedder()
    if chosen == "hash":
        return HashEmbedder()
    raise ValueError(
        f"Unknown embedder {chosen!r}. Try minilm, bge-small, openrouter:<model>, offline or hash."
    )
