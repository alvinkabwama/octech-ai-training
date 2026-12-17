"""Ways to cut a document into chunks, from naive to smarter."""

from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from rag_lab.corpus import Document


@dataclass
class Chunk:
    """A piece of a document plus the facts we keep about where it came from."""

    id: str
    text: str
    source: str
    doc_type: str
    title: str
    index: int  # position of this chunk inside its document (0, 1, 2, ...)

    @property
    def payload(self) -> dict:
        """Everything except the text, as a plain dict (what a vector store keeps as metadata)."""
        return {
            "id": self.id,
            "source": self.source,
            "doc_type": self.doc_type,
            "title": self.title,
            "index": self.index,
        }


def fixed_size(text: str, size: int = 1000, overlap: int = 200) -> list[str]:
    """Cut every ``size`` characters, repeating the last ``overlap`` characters in the next piece.

    The naive method: fast and predictable, but it happily cuts through the middle of a
    sentence or a table.
    """
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    step = size - overlap
    return [text[start : start + size] for start in range(0, max(len(text) - overlap, 1), step)]


def recursive(text: str, size: int = 1000, overlap: int = 200) -> list[str]:
    """Split on the biggest natural break that fits: blank line, line, sentence, then space.

    This is the idea behind LangChain's ``RecursiveCharacterTextSplitter``, in about 25 lines.
    Pieces are packed together until ``size`` is reached, and the tail of each chunk is
    repeated at the start of the next one (``overlap``).
    """
    separators = ["\n\n", "\n", ". ", " "]

    def split(piece: str, level: int) -> list[str]:
        if len(piece) <= size or level >= len(separators):
            return [piece]
        parts = piece.split(separators[level])
        out: list[str] = []
        for part in parts:
            out.extend(split(part, level + 1) if len(part) > size else [part])
        return out

    atoms = [a for a in split(text, 0) if a.strip()]
    chunks: list[str] = []
    current = ""
    for atom in atoms:
        candidate = f"{current}\n{atom}".strip() if current else atom
        if len(candidate) <= size:
            current = candidate
            continue
        if current:
            chunks.append(current)
        tail = current[-overlap:] if overlap and current else ""
        current = f"{tail}\n{atom}".strip() if tail else atom
        if len(current) > size:
            current = atom
    if current:
        chunks.append(current)
    return chunks


def split_sentences(text: str) -> list[str]:
    """A simple sentence splitter: break after . ! ? when a capital letter or a new line follows."""
    pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z#*\-0-9])|\n{2,}", text)
    return [p.strip() for p in pieces if p and p.strip()]


def semantic(
    sentences: list[str], vectors: np.ndarray, percentile: float = 20.0, max_chars: int = 1200
) -> list[str]:
    """Start a new chunk where the meaning changes.

    Compare each sentence with the next one (cosine similarity of their vectors; the vectors
    must be normalised). The weakest links, below the given ``percentile`` of all links, are
    where the topic changes, so we cut there. ``max_chars`` stops a chunk growing forever.
    """
    if len(sentences) < 2:
        return [" ".join(sentences)] if sentences else []
    links = np.sum(vectors[:-1] * vectors[1:], axis=1)
    cut_below = np.percentile(links, percentile)
    chunks: list[str] = []
    current = sentences[0]
    for sentence, link in zip(sentences[1:], links, strict=True):
        if link < cut_below or len(current) + len(sentence) > max_chars:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}"
    chunks.append(current)
    return chunks


def make_chunks(documents: list[Document], method, **kwargs) -> list[Chunk]:
    """Apply ``method(text, **kwargs)`` (e.g. ``fixed_size`` or ``recursive``) to every document."""
    chunks: list[Chunk] = []
    for doc in documents:
        for index, text in enumerate(method(doc.text, **kwargs)):
            chunks.append(
                Chunk(
                    id=f"{doc.source}#{index}",
                    text=text,
                    source=doc.source,
                    doc_type=doc.doc_type,
                    title=doc.title,
                    index=index,
                )
            )
    return chunks


def make_semantic_chunks(
    documents: list[Document], embedder, percentile: float = 20.0, max_chars: int = 1200
) -> list[Chunk]:
    """Chunk every document by meaning: cut where neighbouring sentences differ most."""
    chunks: list[Chunk] = []
    for doc in documents:
        sentences = split_sentences(doc.text)
        if not sentences:
            continue
        pieces = semantic(
            sentences, embedder.encode(sentences), percentile=percentile, max_chars=max_chars
        )
        for index, text in enumerate(pieces):
            chunks.append(
                Chunk(
                    id=f"{doc.source}#{index}",
                    text=text,
                    source=doc.source,
                    doc_type=doc.doc_type,
                    title=doc.title,
                    index=index,
                )
            )
    return chunks
