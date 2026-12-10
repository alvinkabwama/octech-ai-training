from pathlib import Path

import pytest

from exercises.common import knowledge

WEEK_3 = Path(knowledge.__file__).resolve().parents[1] / "week-3-rag"


def test_corpus_has_the_letters_and_the_long_documents_but_not_the_poisoned_letter():
    corpus = knowledge.load_corpus()
    assert "hr_01.txt" in corpus and "14 days of annual leave" in corpus["hr_01.txt"]
    assert {"records_policy.txt", "registry_procedures_manual.txt", "retention_schedule.txt"} <= (
        set(corpus)
    )
    assert len(corpus) == 23
    assert not any(name.startswith("poisoned") for name in corpus)
    assert list(corpus) == sorted(corpus)


def test_duplicate_file_names_are_rejected(tmp_path):
    for folder in ("a", "b"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "x.txt").write_text("text", encoding="utf-8")
    with pytest.raises(ValueError, match="x.txt"):
        knowledge.load_corpus((tmp_path / "a", tmp_path / "b"))


BLOCKS = """# My golden questions

question: Who moved to Plot 12 Sample Road?
answer: Lakeview Example Traders
source: correspondence_01.txt
keywords: Lakeview, Plot 12

question: How many office chairs were requested?
answer: 12 office chairs
source: `procurement_01.txt`
"""


def test_parse_golden_reads_blocks_and_fills_missing_keywords():
    assert knowledge.parse_golden(BLOCKS) == [
        knowledge.GoldenQuestion(
            "Who moved to Plot 12 Sample Road?",
            "Lakeview Example Traders",
            "correspondence_01.txt",
            ("Lakeview", "Plot 12"),
        ),
        knowledge.GoldenQuestion(
            "How many office chairs were requested?",
            "12 office chairs",
            "procurement_01.txt",
            ("12", "office", "chairs"),
        ),
    ]


def test_parse_golden_copes_with_windows_line_endings_and_a_byte_order_mark():
    text = knowledge.BOM + BLOCKS.replace("\n", "\r\n")
    assert knowledge.parse_golden(text) == knowledge.parse_golden(BLOCKS)


def test_a_table_is_not_read():
    with pytest.raises(ValueError, match="blank line between blocks"):
        knowledge.parse_golden(
            "| # | Question | Answer | Source |\n|-|-|-|-|\n| 1 | Why? | x | a.txt |"
        )


@pytest.mark.parametrize(
    ("answer", "expected"),
    [("14 days.", ("14", "days")), ("(Joan Samplewell), HR", ("Joan", "Samplewell", "HR"))],
)
def test_missing_keywords_are_the_first_answer_words_without_punctuation(answer, expected):
    [item] = knowledge.parse_golden(f"question: Q?\nanswer: {answer}\nsource: hr_01.txt")
    assert item.keywords == expected


def test_a_question_without_a_source_is_kept_like_the_lab_does():
    [item] = knowledge.parse_golden("question: Why?\nanswer: because")
    assert item.source == "golden"


def test_a_source_with_a_folder_is_reduced_to_the_file_name():
    [item] = knowledge.parse_golden("question: Q?\nsource: long/retention_schedule.txt")
    assert item.source == "retention_schedule.txt"


def test_shipped_long_document_questions_point_at_real_files():
    questions = knowledge.load_golden(WEEK_3 / "golden_long.md")
    corpus = knowledge.load_corpus()
    assert len(questions) == 8
    for item in questions:
        assert item.source in corpus
        for keyword in item.keywords:
            assert keyword.lower() in corpus[item.source].lower(), (item.question, keyword)


LAB_CASES = (
    BLOCKS
    + """
question: How many days did Joan ask for?
answer: 14 days.

question: Who sent it?
answer: (Joan Samplewell), HR
source: long/hr_01.txt
"""
)


@pytest.mark.parametrize("name", ["golden_long.md", None])
def test_the_lab_reads_the_same_questions(tmp_path, name):
    corpus = pytest.importorskip("rag_lab.corpus")
    path = WEEK_3 / name if name else tmp_path / "golden_questions.md"
    if name is None:
        path.write_text(LAB_CASES, encoding="utf-8")
    ours = knowledge.load_golden(path)
    theirs = corpus.load_golden(path)
    assert [(q.question, list(q.keywords)) for q in ours] == [
        (t.question, t.keywords) for t in theirs
    ]
