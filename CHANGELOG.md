# Changelog

All notable changes to this repository. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Added

- Week 3 (RAG) exercise in `exercises/week-3-rag/`: lesson, starter, tests that never call a
  model or load the embedding model, eight shipped golden questions on the long documents and a
  retrieval score script. See `docs/decisions/0004-week-3-embeddings-and-corpus.md`.
- Shared helpers `exercises/common/embeddings.py` (sentence-transformers, loaded on first use)
  and `exercises/common/knowledge.py` (the week 3 documents and the golden questions parser),
  with a fake embedder for tests.
- A pre-read on embeddings, chunking and cosine similarity (`docs/pre-read-embeddings.md`).
- The RAG lab for weeks 3 and 4 (`exercises/rag-lab/`): eight notebooks, the `rag_lab` helper
  package, a fictional knowledge base with 150 test questions, pinned requirements and tests, and
  a guide (`docs/rag-lab-guide.md`). See `docs/decisions/0001-rag-lab-in-the-training-repo.md`.
  Notebook 04 compares only free OpenRouter embedders listed on 5 December 2026. The lab's install hints use `%pip` inside a notebook.
  Notebooks 07 and 08 rerank a seeded sample of 50 questions by default
  (`docs/decisions/0003-rerank-a-sample-of-questions.md`), cells over a minute say how long they
  take, and notebook 01 stops with a message on a Python older than 3.11.5.
- Three longer invented mini-EDRMS documents in `mini_edrms/samples/long/`. See
  `docs/decisions/0002-long-sample-documents.md`.

### Changed

- `TRAINEES.md`: the calendar for weeks 3 to 9 (week 3 released Mon 14 Dec 2026, due Wed 23 Dec;
  demo day Fri 19 Feb 2027).
- RAG lab guide: how to check the Python version, which assignment follows which notebook, and
  what to do when a model cell fails on the first run.
- The main test run now includes the RAG lab tests (skipped without the lab packages), and
  Jupyter's `.ipynb_checkpoints/` folders are ignored by git.
- Week 2 lesson: Windows PowerShell commands beside every curl command, Swagger accepted for
  the API calls, and clearer wording on what to paste in the pull request.
