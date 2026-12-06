"""Glue: chunks -> vectors -> store -> a retrieve function. Used by the later notebooks."""

from __future__ import annotations

from collections.abc import Callable

from rag_lab.chunking import Chunk
from rag_lab.store import NumpyStore


def build_store(chunks: list[Chunk], embedder, texts: list[str] | None = None) -> NumpyStore:
    """Embed every chunk and put the vectors in a ``NumpyStore``.

    ``texts`` lets you embed something other than the chunk text (for example the chunk with
    its title or an LLM-written context in front) while the store still returns the original text.
    """
    store = NumpyStore()
    to_embed = texts if texts is not None else [c.text for c in chunks]
    store.add(embedder.encode(to_embed), [c.text for c in chunks], [c.payload for c in chunks])
    return store


def dense_retriever(store: NumpyStore, embedder) -> Callable[[str, int], list[str]]:
    """A ``retrieve(question, k) -> list of chunk texts`` function for ``evaluate_retrieval``."""

    def retrieve(question: str, k: int = 5) -> list[str]:
        return [hit.text for hit in store.search(embedder.encode_query(question), k=k)]

    return retrieve
