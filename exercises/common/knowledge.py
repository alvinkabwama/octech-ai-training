"""The documents week 3 answers from, and the golden questions that score it.

Golden questions use the same block format as the RAG lab (``rag_lab.corpus.load_golden``)::

    question: Who moved to Plot 12 Sample Road?
    answer: Lakeview Example Traders
    source: correspondence_01.txt
    keywords: Lakeview, Plot 12

One blank line between blocks. ``keywords`` are words the right passage must contain; when
they are missing, the first three words of the answer are used, as in the lab.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SAMPLES_DIR = ROOT / "mini_edrms" / "samples"
LONG_DIR = SAMPLES_DIR / "long"
# The poisoned letter is kept for week 7 (prompt injection).
EXCLUDED_PREFIX = "poisoned"
BOM = chr(0xFEFF)  # Windows editors may start a file with this invisible mark


@dataclass(frozen=True)
class GoldenQuestion:
    """A question whose right answer, the file proving it and its key words are known."""

    question: str
    answer: str
    source: str
    keywords: tuple[str, ...]


def load_corpus(folders: Sequence[Path] = (SAMPLES_DIR, LONG_DIR)) -> dict[str, str]:
    """File name -> text for every ``.txt`` document in ``folders``, sorted by name.

    By default: the 20 mini-EDRMS letters and the three long documents, without the
    poisoned letter.
    """
    documents: dict[str, str] = {}
    for folder in folders:
        for path in folder.glob("*.txt"):
            if path.name.startswith(EXCLUDED_PREFIX):
                continue
            if path.name in documents:
                raise ValueError(f"Two documents are called {path.name}")
            documents[path.name] = path.read_text(encoding="utf-8").strip()
    return dict(sorted(documents.items()))


def _first_words(text: str, count: int) -> tuple[str, ...]:
    """The first ``count`` words of ``text``, without the punctuation around them (as the lab)."""
    words = [word.strip(".,;:!?()'" + '"') for word in text.split()]
    return tuple(word for word in words if word)[:count]


def _file_name(source: str | None) -> str:
    name = (source or "").strip().strip("`").replace("\\", "/").rsplit("/", 1)[-1]
    return name or "golden"


def parse_golden(text: str) -> list[GoldenQuestion]:
    """Read golden questions written as blocks of ``question:``, ``answer:``, ``source:``
    and ``keywords:`` lines.

    A missing ``source:`` becomes ``"golden"``, as in the lab; a folder in front of the file
    name (``long/retention_schedule.txt``, as the notebooks write it) is dropped.

    Raises:
        ValueError: If no block has a ``question:`` line.
    """
    questions: list[GoldenQuestion] = []
    for block in text.lstrip(BOM).replace("\r\n", "\n").split("\n\n"):
        fields: dict[str, str] = {}
        for line in block.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip().lower().lstrip("-* ")] = value.strip()
        if "question" not in fields:
            continue  # a heading or a note, not a question
        answer = fields.get("answer", "")
        keywords = tuple(
            k.strip() for k in fields.get("keywords", "").split(",") if k.strip()
        ) or _first_words(answer, 3)
        questions.append(
            GoldenQuestion(fields["question"], answer, _file_name(fields.get("source")), keywords)
        )
    if not questions:
        raise ValueError(
            "No questions found. Use blocks of 'question:', 'answer:', 'source:' and "
            "'keywords:' lines, one blank line between blocks (a table will not be read)."
        )
    return questions


def load_golden(path: Path) -> list[GoldenQuestion]:
    """Read a golden questions file (see ``parse_golden``)."""
    return parse_golden(Path(path).read_text(encoding="utf-8-sig"))
