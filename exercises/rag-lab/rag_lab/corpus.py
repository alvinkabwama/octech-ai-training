"""Load the Insurellm knowledge base and its question set.

Insurellm is a fictional insurance-tech company. The knowledge base and the 150 test
questions come from Ed Donner's ``llm_engineering`` course (MIT licence, see NOTICE).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from rag_lab import INSURELLM_DIR


@dataclass
class Document:
    """One whole file from the knowledge base."""

    text: str
    source: str  # path relative to the knowledge base, e.g. "employees/Employee Avery Lancaster.md"
    doc_type: str  # the folder: company, contracts, employees or products
    title: str


@dataclass
class TestQuestion:
    """A question with the words a good answer (and a good retrieval) must contain."""

    question: str
    keywords: list[str]
    reference_answer: str
    category: str
    extra: dict = field(default_factory=dict)


def load_documents(kb_dir: Path | None = None) -> list[Document]:
    """Read every ``.md`` file under the knowledge base, oldest folder name first."""
    root = kb_dir or INSURELLM_DIR / "knowledge-base"
    documents: list[Document] = []
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        documents.append(
            Document(
                text=path.read_text(encoding="utf-8"),
                source=relative.as_posix(),
                doc_type=relative.parts[0],
                title=path.stem,
            )
        )
    return documents


def load_tests(path: Path | None = None) -> list[TestQuestion]:
    """Read the question set (one JSON object per line)."""
    file = path or INSURELLM_DIR / "tests.jsonl"
    tests: list[TestQuestion] = []
    for line in file.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        tests.append(
            TestQuestion(
                question=row["question"],
                keywords=row["keywords"],
                reference_answer=row["reference_answer"],
                category=row["category"],
            )
        )
    return tests


def load_mini_edrms(samples_dir: Path | None = None) -> list[Document]:
    """The 21 synthetic mini-EDRMS letters and forms (text versions), labelled by category.

    Looks in ``<repo>/mini_edrms/samples``. Each letter is only a few lines long, which is
    itself a lesson: one letter is one chunk.
    """
    import csv

    from rag_lab.llm import repo_root

    if samples_dir is None:
        root = repo_root()
        if root is None:
            raise FileNotFoundError("Run the notebook from inside the octech-ai-training repo.")
        samples_dir = root / "mini_edrms" / "samples"
    documents: list[Document] = []
    with (samples_dir / "labels.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            text = (samples_dir / f"{row['file']}.txt").read_text(encoding="utf-8")
            documents.append(
                Document(
                    text=text,
                    source=f"{row['file']}.txt",
                    doc_type=row["category"],
                    title=row["file"],
                )
            )
    return documents


def load_mini_edrms_long(samples_dir: Path | None = None) -> list[Document]:
    """The three long mini-EDRMS documents (policy, procedures manual, retention schedule).

    Invented text, a few pages each, in ``<repo>/mini_edrms/samples/long``. Unlike the letters,
    they are long enough for the way you chunk them to matter.
    """
    from rag_lab.llm import repo_root

    if samples_dir is None:
        root = repo_root()
        if root is None:
            raise FileNotFoundError("Run the notebook from inside the octech-ai-training repo.")
        samples_dir = root / "mini_edrms" / "samples"
    return [
        Document(
            text=path.read_text(encoding="utf-8"),
            source=f"long/{path.name}",
            doc_type="long",
            title=path.stem,
        )
        for path in sorted((samples_dir / "long").glob("*.txt"))
    ]


def _first_words(text: str, count: int) -> list[str]:
    """The first ``count`` words of ``text``, without the punctuation around them."""
    words = [word.strip(".,;:!?()'" + '"') for word in text.split()]
    return [word for word in words if word][:count]


def load_golden(path: Path | str) -> list[TestQuestion]:
    """Read your own question set (a ``golden_questions.md`` file).

    Format, one block per question, blocks separated by a blank line::

        question: Who moved to Plot 12 Sample Road?
        answer: Lakeview Example Traders
        source: correspondence_01.txt
        keywords: Lakeview, Plot 12        (optional: words the right passage must contain)

    When ``keywords`` is missing, the first three words of the answer are used.
    """
    text = Path(path).read_text(encoding="utf-8-sig")  # Windows editors may add a byte order mark
    tests: list[TestQuestion] = []
    for block in text.split("\n\n"):
        fields: dict[str, str] = {}
        for line in block.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                fields[key.strip().lower().lstrip("-* ")] = value.strip()
        if "question" not in fields:
            continue  # a heading or a note, not a question
        answer = fields.get("answer", "")
        keywords = [
            k.strip() for k in fields.get("keywords", "").split(",") if k.strip()
        ] or _first_words(answer, 3)
        tests.append(
            TestQuestion(
                question=fields["question"],
                keywords=keywords,
                reference_answer=answer,
                category=fields.get("source", "golden"),
            )
        )
    if not tests:
        raise ValueError(
            f"No questions found in {path}. Use blocks of 'question:', 'answer:', "
            "'source:' and 'keywords:' "
            "lines, one blank line between blocks (a table will not be read)."
        )
    return tests
