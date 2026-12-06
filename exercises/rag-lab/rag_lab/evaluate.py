"""Measure retrieval honestly: did the right chunks come back, and how high up?

A test question carries ``keywords``: words a good answer must contain (for example the
name "Maxine Thompson" for "Who won the 2023 award?"). A retrieval is good when chunks that
contain those keywords appear near the top of the results.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable

import pandas as pd

from rag_lab.corpus import TestQuestion
from rag_lab.llm import BudgetExceeded, LLMBudget, ask


def score_retrieval(retrieved_texts: list[str], keywords: list[str]) -> dict[str, float]:
    """Score one retrieval against its keywords.

    * ``mrr``: for each keyword, 1 / rank of the first chunk containing it; averaged.
      1.0 = always first.
    * ``ndcg``: like MRR but looks at every retrieved chunk holding the keyword, top ranks counting
      most: 1.0 when those chunks all come first.
    * ``coverage``: the share of keywords found anywhere in the retrieved chunks.
    * ``hit``: 1 if *every* keyword was found, else 0.
    """
    lowered = [t.lower() for t in retrieved_texts]
    mrrs, ndcgs, found = [], [], 0
    for keyword in keywords:
        word = keyword.lower()
        relevance = [1 if word in text else 0 for text in lowered]
        first = next((rank for rank, rel in enumerate(relevance, start=1) if rel), None)
        mrrs.append(1.0 / first if first else 0.0)
        found += 1 if first else 0
        dcg = sum(rel / math.log2(rank + 1) for rank, rel in enumerate(relevance, start=1))
        ideal = sum(
            rel / math.log2(rank + 1)
            for rank, rel in enumerate(sorted(relevance, reverse=True), start=1)
        )
        ndcgs.append(dcg / ideal if ideal else 0.0)
    count = max(len(keywords), 1)
    return {
        "mrr": sum(mrrs) / count,
        "ndcg": sum(ndcgs) / count,
        "coverage": found / count,
        "hit": 1.0 if found == len(keywords) else 0.0,
    }


def evaluate_retrieval(
    retrieve: Callable[[str, int], list[str]], tests: list[TestQuestion], k: int = 5
) -> pd.DataFrame:
    """Run each question through ``retrieve(question, k) -> list of chunk texts``.

    Returns one row per question.
    """
    rows = []
    for test in tests:
        scores = score_retrieval(retrieve(test.question, k), test.keywords)
        rows.append({"question": test.question, "category": test.category, **scores})
    return pd.DataFrame(rows)


def evaluate_vectors(
    chunk_vectors, chunk_texts: list[str], question_vectors, tests: list[TestQuestion], k: int = 5
) -> pd.DataFrame:
    """Like ``evaluate_retrieval`` but on ready-made vectors, so questions are embedded at once.

    Use this with API embedders: 150 questions in one request instead of 150 requests.
    """
    import numpy as np

    top = np.argsort(-(question_vectors @ chunk_vectors.T), axis=1)[:, :k]
    rows = []
    for test, indices in zip(tests, top, strict=True):
        scores = score_retrieval([chunk_texts[i] for i in indices], test.keywords)
        rows.append({"question": test.question, "category": test.category, **scores})
    return pd.DataFrame(rows)


def sample_indices(total: int, size: int, seed: int = 7) -> list[int]:
    """A repeatable choice of ``size`` question numbers out of ``total``, in order.

    Reranking is slow, so notebooks 07 and 08 score a sample. A ``size`` of ``total`` or more
    gives every question.
    """
    if size < 1:
        raise ValueError(f"size must be at least 1, not {size}")
    if size >= total:
        return list(range(total))
    import numpy as np

    chosen = np.random.default_rng(seed).choice(total, size=size, replace=False)
    return sorted(int(i) for i in chosen)


def summarise(results: pd.DataFrame) -> pd.Series:
    """The headline numbers for one run."""
    return results[["mrr", "ndcg", "coverage", "hit"]].mean().round(3)


JUDGE_PROMPT = """You are grading an answer from a company question-answering assistant.
Question: {question}
Reference answer: {reference}
Assistant's answer: {answer}

Reply with JSON only, like {{"accuracy": 4, "completeness": 5, "feedback": "one sentence"}}.
accuracy: 1 (wrong) to 5 (perfect). Any wrong answer scores 1.
completeness: 1 (missing key facts) to 5 (every fact in the reference answer is present)."""


def judge_answer(question: str, answer: str, reference: str, budget: LLMBudget) -> dict:
    """Ask a free model to grade an answer against the reference. Uses one model call (cached)."""
    reply = ask(
        [
            {
                "role": "user",
                "content": JUDGE_PROMPT.format(
                    question=question, reference=reference, answer=answer
                ),
            }
        ],
        budget=budget,
    )
    start, end = reply.find("{"), reply.rfind("}")
    try:
        return json.loads(reply[start : end + 1])
    except (ValueError, json.JSONDecodeError):
        return {
            "accuracy": None,
            "completeness": None,
            "feedback": f"could not read the judge's reply: {reply[:80]}",
        }


__all__ = [
    "BudgetExceeded",
    "evaluate_retrieval",
    "evaluate_vectors",
    "judge_answer",
    "sample_indices",
    "score_retrieval",
    "summarise",
]
