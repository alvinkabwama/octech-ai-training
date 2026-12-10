"""Local embeddings: text in, vectors out. Runs on your own computer, never OpenRouter.

It uses the same model and package as the RAG lab notebooks (``all-MiniLM-L6-v2`` from
sentence-transformers), installed with ``exercises/rag-lab/requirements-rag.txt``. If you have
run notebooks 01 to 04, the model is already downloaded; otherwise the first call downloads
about 90 MB. It costs none of your free requests.

    from exercises.common import embeddings

    [vector] = embeddings.embed(["How long is annual leave?"])   # 384 numbers, length 1

The package is imported only when a vector is first needed, so the tests (which use a fake)
never load it.
"""

from __future__ import annotations

from collections.abc import Sequence
from functools import lru_cache
from typing import Any

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
INSTALL_HINT = (
    "python -m pip install -r exercises/rag-lab/requirements-rag.txt  (use the python inside .venv)"
)


class EmbeddingError(RuntimeError):
    """The local embedding model could not be loaded."""


@lru_cache(maxsize=1)
def get_model() -> Any:
    """Load the embedding model once and reuse it.

    Raises:
        EmbeddingError: If the package is missing or the model can't be downloaded.
    """
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise EmbeddingError(
            f"sentence-transformers is not installed. Run: {INSTALL_HINT}"
        ) from error
    try:
        return SentenceTransformer(MODEL_NAME)
    except Exception as error:  # download and file errors come in many types
        raise EmbeddingError(
            f"Could not load {MODEL_NAME}. The first run needs internet. Details: {error}"
        ) from error


def embed(texts: Sequence[str]) -> list[list[float]]:
    """One vector per text, in the same order. Each vector has length 1."""
    if not texts:
        return []
    vectors = get_model().encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
    return [[float(value) for value in vector] for vector in vectors]
