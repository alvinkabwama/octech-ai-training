import sys

import pytest

from exercises.common import embeddings

REAL_GET_MODEL = embeddings.get_model  # captured before the autouse fixture replaces it


class _Model:
    def __init__(self):
        self.kwargs = None

    def encode(self, texts, **kwargs):
        self.kwargs = kwargs
        return [[1, len(t)] for t in texts]


def test_embed_returns_plain_float_lists_and_asks_for_unit_vectors(monkeypatch):
    model = _Model()
    monkeypatch.setattr(embeddings, "get_model", lambda: model)
    vectors = embeddings.embed(["ab", "abcd"])
    assert vectors == [[1.0, 2.0], [1.0, 4.0]]
    assert all(type(value) is float for vector in vectors for value in vector)
    assert model.kwargs["normalize_embeddings"] is True


def test_embed_nothing_does_not_load_the_model():
    assert embeddings.embed([]) == []  # get_model is blocked in tests: calling it would raise


def test_importing_the_module_does_not_import_the_package():
    # the tests must stay fast and offline: the heavy package loads only on first use
    assert "sentence_transformers" not in embeddings.__dict__


def test_missing_package_explains_how_to_install(monkeypatch):
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    REAL_GET_MODEL.cache_clear()
    with pytest.raises(embeddings.EmbeddingError, match="requirements-rag.txt"):
        REAL_GET_MODEL()
    REAL_GET_MODEL.cache_clear()


def test_tests_cannot_load_the_real_model():
    with pytest.raises(RuntimeError, match="fake_embeddings"):
        embeddings.embed(["text"])


def test_fake_embeddings_score_shared_words_higher(fake_embeddings):
    leave, same, other = embeddings.embed(["annual leave days", "annual leave", "archive boxes"])

    def dot(a, b):
        return sum(x * y for x, y in zip(a, b, strict=True))

    assert dot(leave, same) > dot(leave, other)
    assert fake_embeddings.calls == [["annual leave days", "annual leave", "archive boxes"]]
