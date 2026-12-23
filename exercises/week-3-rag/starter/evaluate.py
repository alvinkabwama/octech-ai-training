"""Score your retrieval on golden questions. No model calls; nothing to change here.

    .venv/bin/python exercises/week-3-rag/starter/evaluate.py            # macOS / Linux
    .venv\\Scripts\\python exercises\\week-3-rag\\starter\\evaluate.py      # PowerShell

It scores two files: your own `golden_questions.md` (the warm-up) and the shipped
`golden_long.md`. Pass other files as arguments to score those instead.

The rule is the RAG lab's: a question is a HIT when every one of its keywords appears in the
chunks that `retrieve()` returns (top 3, at least MIN_SCORE). MRR says how high up: for each
keyword, 1 / the rank of the first chunk holding it, averaged (1.0 = always first).
"""

import sys
from collections.abc import Sequence
from pathlib import Path

from rag import MIN_SCORE, TOP_K, embed, retrieve

from exercises.common import knowledge
from exercises.common.embeddings import EmbeddingError

WEEK = Path(__file__).resolve().parents[1]
DEFAULT_FILES = (WEEK / "golden_questions.md", WEEK / "golden_long.md")


def score(texts: Sequence[str], keywords: Sequence[str]) -> tuple[bool, float]:
    """(hit, mrr) for one question: hit if every keyword is in some retrieved text."""
    lowered = [text.lower() for text in texts]
    ranks = [
        next((rank for rank, text in enumerate(lowered, start=1) if word.lower() in text), None)
        for word in keywords
    ]
    hit = all(rank is not None for rank in ranks)
    mrr = sum(1 / rank for rank in ranks if rank) / max(len(ranks), 1)
    return hit, mrr


def evaluate_file(path: Path, index) -> tuple[int, int, float]:
    """Print one line pair per question; return (hits, questions, mean MRR)."""
    questions = knowledge.load_golden(path)
    print(f"\n=== {path.name}: {len(questions)} questions (top {TOP_K}, MIN_SCORE {MIN_SCORE})")
    hits, mrr_total = 0, 0.0
    for item in questions:
        passed = retrieve(item.question, index)
        top = retrieve(item.question, index, min_score=-1.0)
        hit, mrr = score([h.chunk.text for h in passed], item.keywords)
        hits += hit
        mrr_total += mrr
        source_back = any(h.chunk.source == item.source for h in passed)
        ranking = ", ".join(f"{h.chunk.source} {h.score:.2f}" for h in top)
        print(f"{'HIT ' if hit else 'MISS'} mrr {mrr:.2f}  {item.question}")
        print(f"     keywords {', '.join(item.keywords)}; wanted {item.source}", end="")
        print(f" ({'came back' if source_back else 'NOT back'}); top: {ranking}")
    mean = mrr_total / max(len(questions), 1)
    print(f"--- {path.name}: {hits} of {len(questions)} hits, mean MRR {mean:.2f}")
    return hits, len(questions), mean


def main(argv: list[str]) -> int:
    paths = [Path(arg) for arg in argv] or list(DEFAULT_FILES)
    missing = [path for path in paths if not path.is_file()]
    if missing:
        names = ", ".join(str(path) for path in missing)
        print(
            f"Not found: {names}. Write your golden questions first (LESSON.md).", file=sys.stderr
        )
        return 1
    try:
        index = embed(knowledge.load_corpus())
        print(f"Index: {len(index)} chunks from {len(knowledge.load_corpus())} documents")
        for path in paths:
            evaluate_file(path, index)
    except NotImplementedError as error:
        print(f"Not done yet: {error}. Finish starter/rag.py first.", file=sys.stderr)
        return 1
    except (ValueError, EmbeddingError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
