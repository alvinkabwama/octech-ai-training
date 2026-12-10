import openai
import pytest

from exercises.common import knowledge, llm
from exercises.common.testing import api_error

DOCS = {
    "hr_01.txt": "I apply for 14 days of annual leave.\n\nName: Joan Samplewell.",
    "procurement_02.txt": "Supply of 50 archive boxes at UGX 25,000 each.",
    "legal_04.txt": "The court hearing is set for 15 July 2026.",
}
QUESTION = "How many days of annual leave?"


@pytest.fixture
def rag(load_starter):
    return load_starter("rag")


@pytest.fixture
def index(rag, fake_embeddings):
    return rag.embed(DOCS)


def test_system_prompt_sets_the_rules(rag):
    assert "TODO" not in rag.SYSTEM_PROMPT
    assert rag.I_DONT_KNOW in rag.SYSTEM_PROMPT
    assert "[1]" in rag.SYSTEM_PROMPT


def test_short_paragraphs_are_packed_into_one_chunk(rag):
    chunks = rag.chunk("a.txt", "One.\n\nTwo.", max_chars=100)
    assert chunks == [rag.Chunk("a.txt", "One.\n\nTwo.")]


def test_paragraphs_that_do_not_fit_start_a_new_chunk(rag):
    chunks = rag.chunk("a.txt", "aaaa aaaa\n\n\nbbbb bbbb\n\n", max_chars=12)
    assert [c.text for c in chunks] == ["aaaa aaaa", "bbbb bbbb"]


def test_a_long_paragraph_is_split_between_words(rag):
    chunks = rag.chunk("a.txt", "one two three four five", max_chars=9)
    assert [c.text for c in chunks] == ["one two", "three", "four five"]


def test_a_word_longer_than_the_limit_is_cut(rag):
    chunks = rag.chunk("a.txt", "abcdefghij", max_chars=4)
    assert [c.text for c in chunks] == ["abcd", "efgh", "ij"]


def test_empty_text_gives_no_chunks_and_bad_limit_raises(rag):
    assert rag.chunk("a.txt", "  \n\n ") == []
    with pytest.raises(ValueError):
        rag.chunk("a.txt", "text", max_chars=0)


def test_long_documents_are_split_and_letters_are_not(rag):
    corpus = knowledge.load_corpus()
    assert len(rag.chunk("hr_01.txt", corpus["hr_01.txt"])) == 1
    pieces = rag.chunk("records_policy.txt", corpus["records_policy.txt"])
    assert len(pieces) > 5
    assert all(len(piece.text) <= rag.MAX_CHUNK_CHARS for piece in pieces)
    assert all(piece.source == "records_policy.txt" for piece in pieces)


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [([1, 0], [2, 0], 1.0), ([1, 0], [0, 1], 0.0), ([1, 0], [-1, 0], -1.0), ([0, 0], [1, 1], 0.0)],
)
def test_cosine_similarity(rag, a, b, expected):
    assert rag.cosine_similarity(a, b) == pytest.approx(expected)


def test_embed_embeds_all_chunks_in_one_batch(rag, fake_embeddings):
    index = rag.embed(DOCS)
    assert [piece.source for piece, _ in index] == list(DOCS)
    assert fake_embeddings.calls == [[piece.text for piece, _ in index]]


def test_retrieve_returns_the_best_chunks_first(rag, index):
    hits = rag.retrieve(QUESTION, index, k=2, min_score=-1.0)
    assert len(hits) == 2
    assert hits[0].chunk.source == "hr_01.txt"
    assert hits[0].score >= hits[1].score


def test_retrieve_drops_weak_matches(rag, index):
    assert rag.retrieve("zebra giraffe", index, min_score=0.1) == []


def test_messages_number_the_sources(rag, index):
    hits = rag.retrieve(QUESTION, index, k=2, min_score=-1.0)
    system, user = rag.build_prompt(QUESTION, hits)
    assert system == {"role": "system", "content": rag.SYSTEM_PROMPT}
    assert user["role"] == "user"
    assert "[1] (hr_01.txt)" in user["content"] and "[2] (" in user["content"]
    assert hits[0].chunk.text in user["content"] and QUESTION in user["content"]


def test_cited_sources_ignores_invented_numbers_and_repeats(rag):
    hits = [rag.Hit(rag.Chunk(name, "t"), 0.9) for name in ("a.txt", "b.txt", "a.txt")]
    assert rag.cited_sources("x [2] y [1][3] z [7] [0] [2]", hits) == ("b.txt", "a.txt")


def test_answer_cites_its_source(rag, index, fake_llm):
    fake_llm.queue("Joan applied for 14 days [1].")
    result = rag.answer(f"  {QUESTION}  ", index)
    assert result == rag.Answer("Joan applied for 14 days [1].", ("hr_01.txt",))
    assert fake_llm.calls[0]["temperature"] == 0


def test_nothing_relevant_means_i_dont_know_without_a_model_call(rag, index, fake_llm):
    assert rag.answer("zebra giraffe", index) == rag.Answer(rag.I_DONT_KNOW, ())
    assert fake_llm.calls == []


@pytest.mark.parametrize(
    "reply",
    [
        "Joan applied for 14 days.",  # no citation
        "It is 14 days [9].",  # cites a source that was never given
        "I don’t know that from the documents I have. [1]",  # curly apostrophe
    ],
)
def test_unsupported_replies_become_i_dont_know(rag, index, fake_llm, reply):
    fake_llm.queue(reply)
    assert rag.answer(QUESTION, index) == rag.Answer(rag.I_DONT_KNOW, ())


@pytest.mark.parametrize("failure", [llm.LLMError("boom"), api_error()])
def test_model_failure_gives_the_fallback(rag, index, monkeypatch, failure):
    def fail(*_args, **_kwargs):
        raise failure

    monkeypatch.setattr(llm, "chat", fail)
    assert isinstance(failure, (llm.LLMError, openai.APIError))
    assert rag.answer(QUESTION, index) == rag.Answer(rag.FALLBACK_REPLY, ())


@pytest.mark.parametrize("question", ["", "   ", "x" * 501])
def test_bad_questions_are_rejected_before_any_work(rag, index, fake_llm, question):
    with pytest.raises(ValueError):
        rag.answer(question, index)
    assert fake_llm.calls == []


def test_question_text_is_never_printed(rag, index, fake_llm, capsys):
    fake_llm.queue("Yes [1].")
    rag.answer("How many days of annual leave, 0700 000 001?", index)
    assert "0700" not in capsys.readouterr().out
