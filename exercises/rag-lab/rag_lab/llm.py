"""Calling a model from the notebooks, kindly: cached, counted, and clear when there is no key.

Free OpenRouter models allow 20 requests/minute and 50/day, so every notebook gets a small
``LLMBudget`` and every reply is saved to ``data/cache/llm_cache.json``. Run a notebook twice
and the second run costs no requests.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from functools import lru_cache
from pathlib import Path

from rag_lab import CACHE_DIR, LAB_DIR

LLM_CACHE_FILE = CACHE_DIR / "llm_cache.json"


class NoKeyError(RuntimeError):
    """There is no OPENROUTER_API_KEY, so a model call is not possible."""


class ModelCallFailed(NoKeyError):
    """A request was sent and failed (rate limit, empty reply, refused key).

    It is a kind of ``NoKeyError`` so that every notebook cell which skips politely without a
    key also skips politely when the free tier says no.
    """


class BudgetExceeded(RuntimeError):
    """The notebook used up the number of model calls it planned for."""


def repo_root() -> Path | None:
    """The training repo that holds exercises/common/llm.py (the helper the exercises use)."""
    override = os.environ.get("OCTECH_REPO")
    if override and (Path(override) / "exercises" / "common" / "llm.py").exists():
        return Path(override)
    for parent in [LAB_DIR, *LAB_DIR.parents]:
        if (parent / "exercises" / "common" / "llm.py").exists():
            return parent
    return None


@lru_cache(maxsize=1)
def _repo_llm():
    root = repo_root()
    if root is None:
        return None
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from exercises.common import llm as repo_llm

    return repo_llm


def llm_available() -> bool:
    """True when an OpenRouter key can be found in the environment or the repo's ``.env``."""
    if os.environ.get("OPENROUTER_API_KEY", "").strip():
        return True
    root = repo_root()
    env_file = (root / ".env") if root else None
    if env_file and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENROUTER_API_KEY=") and line.split("=", 1)[1].strip():
                return True
    return False


def get_client():
    """The OpenAI SDK client pointed at OpenRouter (also used for embeddings)."""
    repo_llm = _repo_llm()
    if repo_llm is None:
        raise NoKeyError(
            "exercises/common/llm.py was not found. "
            "Run the notebooks from inside the training repo."
        )
    try:
        return repo_llm.get_client()
    except repo_llm.LLMError as error:
        raise NoKeyError(str(error)) from error


class LLMBudget:
    """A promise to the free tier: at most ``max_calls`` real requests in this notebook."""

    def __init__(self, max_calls: int = 12) -> None:
        self.max_calls = max_calls
        self.used = 0

    def spend(self) -> None:
        if self.used >= self.max_calls:
            raise BudgetExceeded(
                f"This notebook planned for {self.max_calls} model calls and has used them all."
            )
        self.used += 1

    def __repr__(self) -> str:
        return f"LLMBudget(used {self.used} of {self.max_calls})"


def _load_cache() -> dict[str, str]:
    return json.loads(LLM_CACHE_FILE.read_text(encoding="utf-8")) if LLM_CACHE_FILE.exists() else {}


def ask(
    messages: list[dict],
    budget: LLMBudget | None = None,
    temperature: float = 0.0,
    model: str | None = None,
) -> str:
    """Send ``messages`` to an OpenRouter free model and return the reply (cached on disk).

    Raises:
        NoKeyError: No key is set. Notebooks catch this and skip the cell with a friendly note.
        ModelCallFailed: The request failed (a kind of ``NoKeyError``).
        BudgetExceeded: The notebook's call budget is used up.
    """
    key = hashlib.sha1(
        json.dumps([messages, model, temperature], sort_keys=True).encode()
    ).hexdigest()
    cache = _load_cache()
    if key in cache:
        return cache[key]
    if not llm_available():
        raise NoKeyError(
            "No OPENROUTER_API_KEY found. Add it to your .env file (see the README), "
            "then run this cell again."
        )
    if budget is not None:
        budget.spend()
    repo_llm = _repo_llm()
    if repo_llm is None:
        raise NoKeyError(
            "exercises/common/llm.py was not found. "
            "Run the notebooks from inside the training repo."
        )
    import openai

    try:
        reply = repo_llm.chat(messages, model=model, temperature=temperature)
    except (repo_llm.LLMError, openai.APIError) as error:
        raise ModelCallFailed(f"The model call failed: {error}") from error
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache[key] = reply
    LLM_CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")
    return reply
