"""rag_lab: small helpers shared by the RAG notebooks.

The notebooks teach the ideas; this package holds the plumbing so no notebook repeats it.
Everything here is free to run: local Hugging Face models, OpenRouter free models, and an
offline stand-in embedder for tests and for checking that a notebook runs.
"""

from __future__ import annotations

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
LAB_DIR = PACKAGE_DIR.parent
DATA_DIR = LAB_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
INSURELLM_DIR = DATA_DIR / "insurellm"
