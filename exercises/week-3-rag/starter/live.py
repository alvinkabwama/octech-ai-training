"""Week 3 live run: three questions against your documents and a real OpenRouter model.

Run with `make live WEEK=3` (PowerShell: .venv\\Scripts\\python scripts\\run_week.py live 3).
Uses at most 2 of your 50 free requests: the last question should be answered
"I don't know" without calling the model. The first run downloads the embedding model.
"""

import sys

from rag import answer, embed

from exercises.common import knowledge
from exercises.common.embeddings import EmbeddingError

QUESTIONS = (
    "How many days of annual leave did Joan Samplewell apply for?",
    "How long must payroll registers be kept?",
    "What is the best recipe for banana bread?",
)


def main() -> int:
    try:
        index = embed(knowledge.load_corpus())
        for question in QUESTIONS:
            result = answer(question, index)
            print(f"\nQ: {question}\nA: {result.text}")
            print(f"Sources: {', '.join(result.sources) or 'none'}")
    except NotImplementedError as error:
        print(f"Not done yet: {error}. Finish starter/rag.py first.", file=sys.stderr)
        return 1
    except EmbeddingError as error:
        print(f"Embeddings failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
