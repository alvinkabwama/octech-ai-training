"""Tests for the RAG lab helpers. Stand-in embedders only: nothing is downloaded or called.

The lab has its own packages (``exercises/rag-lab/requirements-rag.txt``). Without them these
tests are skipped, so ``make ci`` still works on a machine that has not installed the lab yet.
"""

import json
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy", reason="install exercises/rag-lab/requirements-rag.txt")
pytest.importorskip("pandas", reason="install exercises/rag-lab/requirements-rag.txt")

from rag_lab.chunking import (  # noqa: E402
    fixed_size,
    make_chunks,
    recursive,
    semantic,
    split_sentences,
)
from rag_lab.corpus import (  # noqa: E402
    Document,
    load_documents,
    load_golden,
    load_mini_edrms,
    load_mini_edrms_long,
    load_tests,
)
from rag_lab.evaluate import score_retrieval  # noqa: E402
from rag_lab.retrieval import reciprocal_rank_fusion  # noqa: E402
from rag_lab.store import NumpyStore  # noqa: E402

PARAGRAPHS = "\n\n".join(f"Paragraph {n} is about shelf {n}. " * 4 for n in range(12))


def test_fixed_size_repeats_the_overlap() -> None:
    pieces = fixed_size("abcdefghij", size=4, overlap=2)

    assert pieces == ["abcd", "cdef", "efgh", "ghij"]


def test_fixed_size_rejects_an_overlap_as_big_as_the_chunk() -> None:
    with pytest.raises(ValueError, match="overlap"):
        fixed_size("abcdefghij", size=4, overlap=4)


def test_recursive_keeps_chunks_within_size_and_keeps_every_paragraph() -> None:
    pieces = recursive(PARAGRAPHS, size=300, overlap=50)

    assert all(len(piece) <= 300 for piece in pieces)
    assert all(any(f"shelf {n}." in piece for piece in pieces) for n in range(12))


def test_split_sentences_breaks_after_full_stops_and_blank_lines() -> None:
    sentences = split_sentences("First one. Second one!\n\nthird starts a paragraph")

    assert sentences == ["First one.", "Second one!", "third starts a paragraph"]


def test_semantic_cuts_where_neighbouring_sentences_differ_most() -> None:
    vectors = np.array([[1, 0], [1, 0], [0, 1], [0, 1]], dtype=np.float32)

    chunks = semantic(["a.", "b.", "c.", "d."], vectors, percentile=20)

    assert chunks == ["a. b.", "c. d."]


def test_make_chunks_records_where_each_chunk_came_from() -> None:
    document = Document(text="abcdefgh", source="x/y.md", doc_type="x", title="y")

    chunks = make_chunks([document], fixed_size, size=4, overlap=0)

    assert [chunk.id for chunk in chunks] == ["x/y.md#0", "x/y.md#1"]
    assert chunks[1].payload == {
        "id": "x/y.md#1",
        "source": "x/y.md",
        "doc_type": "x",
        "title": "y",
        "index": 1,
    }


def _store() -> NumpyStore:
    store = NumpyStore()
    vectors = np.array([[1, 0], [0.6, 0.8], [0, 1]], dtype=np.float32)
    store.add(vectors, ["east", "north-east", "north"], [{"kind": k} for k in ("a", "b", "a")])
    return store


def test_numpy_store_returns_the_nearest_first() -> None:
    hits = _store().search(np.array([1, 0], dtype=np.float32), k=2)

    assert [hit.text for hit in hits] == ["east", "north-east"]
    assert hits[0].score == pytest.approx(1.0)


def test_numpy_store_filters_on_metadata_and_never_pads_with_non_matches() -> None:
    hits = _store().search(np.array([1, 0], dtype=np.float32), k=3, where={"kind": "a"})

    assert [hit.text for hit in hits] == ["east", "north"]


def test_score_retrieval_rewards_an_early_find() -> None:
    scores = score_retrieval(["nothing here", "the gamma ray"], ["gamma"])

    assert scores["mrr"] == pytest.approx(0.5)
    assert scores["coverage"] == 1.0
    assert scores["hit"] == 1.0


def test_score_retrieval_is_not_a_hit_when_a_keyword_is_missing() -> None:
    scores = score_retrieval(["alpha only"], ["alpha", "omega"])

    assert scores["coverage"] == pytest.approx(0.5)
    assert scores["hit"] == 0.0


def test_reciprocal_rank_fusion_favours_items_ranked_well_in_both_lists() -> None:
    fused = reciprocal_rank_fusion([[1, 2, 3], [2, 3, 4]], k=60)

    assert [item for item, _ in fused] == [2, 3, 1, 4]
    assert fused[0][1] == pytest.approx(1 / 62 + 1 / 61)


def _golden(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "golden_questions.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_load_golden_reads_blocks(tmp_path: Path) -> None:
    path = _golden(
        tmp_path,
        "# My questions\n\n"
        "question: Who moved to Plot 12 Sample Road?\n"
        "answer: Lakeview Example Traders\n"
        "source: correspondence_01.txt\n"
        "keywords: Lakeview, Plot 12\n\n"
        "question: How many chairs?\n"
        "answer: 12 office chairs\n"
        "source: procurement_01.txt\n",
    )

    first, second = load_golden(path)

    assert first.keywords == ["Lakeview", "Plot 12"]
    assert first.category == "correspondence_01.txt"
    assert second.keywords == ["12", "office", "chairs"]


def test_load_golden_explains_the_format_when_it_finds_no_questions(tmp_path: Path) -> None:
    path = _golden(tmp_path, "| question | answer |\n|---|---|\n| Who? | Nobody |\n")

    with pytest.raises(ValueError, match="'question:', 'answer:'"):
        load_golden(path)


def test_knowledge_base_and_question_set_are_complete() -> None:
    assert len(load_documents()) == 76
    assert len(load_tests()) == 150


def test_mini_edrms_loader_reads_the_labelled_letters() -> None:
    assert len(load_mini_edrms()) == 21


def test_mini_edrms_long_loader_reads_the_long_documents() -> None:
    documents = load_mini_edrms_long()

    assert [document.source for document in documents] == [
        "long/records_policy.txt",
        "long/registry_procedures_manual.txt",
        "long/retention_schedule.txt",
    ]
    assert all(document.doc_type == "long" for document in documents)
    assert all(len(document.text) > 4000 for document in documents)


@pytest.mark.parametrize("spec", ["hash", "offline"])
def test_stand_in_embedders_give_unit_vectors_and_find_the_obvious_text(spec: str) -> None:
    pytest.importorskip("sklearn", reason="install exercises/rag-lab/requirements-rag.txt")
    from rag_lab.embeddings import get_embedder

    embedder = get_embedder(spec)
    texts = ["annual leave application for staff", "payment receipt for storage services"]
    vectors = embedder.encode(texts)

    assert embedder.is_stand_in
    assert np.linalg.norm(vectors, axis=1) == pytest.approx([1.0, 1.0], abs=1e-5)
    assert int(np.argmax(vectors @ embedder.encode_query("receipt for a payment"))) == 1


def test_load_golden_reads_a_file_saved_with_a_byte_order_mark(tmp_path: Path) -> None:
    path = tmp_path / "golden_questions.md"
    path.write_text("question: Who?\nanswer: Grace Testwright\n", encoding="utf-8-sig")

    (only,) = load_golden(path)

    assert only.question == "Who?"


def test_load_golden_ignores_a_heading_that_mentions_a_question(tmp_path: Path) -> None:
    path = _golden(tmp_path, "## Question: 1\n\nquestion: Who?\nanswer: Grace\n")

    assert [test.question for test in load_golden(path)] == ["Who?"]


def test_load_golden_fallback_keywords_carry_no_punctuation(tmp_path: Path) -> None:
    path = _golden(tmp_path, "question: Who moved?\nanswer: Lakeview, Example Traders.\n")

    (only,) = load_golden(path)

    assert only.keywords == ["Lakeview", "Example", "Traders"]


class _FailingModel:
    """Stands in for ``exercises.common.llm`` when the free tier refuses a request."""

    class LLMError(RuntimeError):
        pass

    def chat(self, *_args, **_kwargs):
        raise self.LLMError("Rate limited: try again later.")


def test_a_failed_model_call_is_reported_the_way_notebooks_catch_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pytest.importorskip("openai")
    from rag_lab import llm as lab_llm

    monkeypatch.setattr(lab_llm, "LLM_CACHE_FILE", tmp_path / "cache.json")
    monkeypatch.setattr(lab_llm, "llm_available", lambda: True)
    monkeypatch.setattr(lab_llm, "_repo_llm", _FailingModel)

    with pytest.raises(lab_llm.NoKeyError, match="Rate limited"):
        lab_llm.ask([{"role": "user", "content": "hello"}])
    assert not (tmp_path / "cache.json").exists()


class _EmbeddingsThatStopWorking:
    """A fake client: two requests succeed, the third fails."""

    def __init__(self) -> None:
        self.embeddings = self
        self.requests = 0

    def create(self, model: str, input: list[str]):
        self.requests += 1
        if self.requests > 2:
            raise RuntimeError("daily limit reached")
        item = type("Item", (), {"embedding": [1.0, 0.0]})
        return type("Response", (), {"data": [item() for _ in input]})()


def test_openrouter_embeddings_already_paid_for_are_kept_when_a_later_request_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pytest.importorskip("openai")
    from rag_lab import embeddings
    from rag_lab import llm as lab_llm

    client = _EmbeddingsThatStopWorking()
    monkeypatch.setattr(embeddings, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(embeddings.OpenRouterEmbedder, "BATCH", 1)
    monkeypatch.setattr(lab_llm, "get_client", lambda: client)
    embedder = embeddings.OpenRouterEmbedder("fake/model:free")

    with pytest.raises(RuntimeError, match="daily limit"):
        embedder.encode(["first text", "second text"])

    saved = next(tmp_path.glob("emb_*.json")).read_text()
    assert embedder._key("first text") in saved


def test_sample_indices_is_repeatable_sorted_and_without_duplicates():
    from rag_lab.evaluate import sample_indices

    first = sample_indices(150, 50)

    assert first == sample_indices(150, 50)
    assert first == sorted(set(first))
    assert len(first) == 50
    assert 0 <= first[0] and first[-1] < 150


@pytest.mark.parametrize("size", [150, 500])
def test_sample_indices_returns_every_question_when_size_reaches_the_total(size):
    from rag_lab.evaluate import sample_indices

    assert sample_indices(150, size) == list(range(150))


def test_sample_indices_rejects_an_empty_sample():
    from rag_lab.evaluate import sample_indices

    with pytest.raises(ValueError):
        sample_indices(150, 0)


def _first_code_cell_of_notebook_01() -> str:
    path = Path(__file__).resolve().parents[1] / "notebooks" / "01_vectors_and_embeddings.ipynb"
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    return "".join(next(c for c in cells if c["cell_type"] == "code")["source"])


@pytest.mark.parametrize("version", [(3, 10, 14), (3, 11, 4)])
def test_notebook_01_stops_with_a_clear_message_on_an_old_python(monkeypatch, version):
    monkeypatch.setattr(sys, "version_info", version)

    with pytest.raises(RuntimeError, match="3.11.5 or newer"):
        exec(_first_code_cell_of_notebook_01(), {})


def test_notebook_01_prints_the_python_version_when_new_enough(monkeypatch, capsys):
    monkeypatch.setattr(sys, "version_info", (3, 11, 5))

    exec(_first_code_cell_of_notebook_01(), {})

    assert capsys.readouterr().out.startswith("Python ")
