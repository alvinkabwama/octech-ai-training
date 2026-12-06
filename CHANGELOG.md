# Changelog

All notable changes to this repository. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Added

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

- The main test run now includes the RAG lab tests (skipped without the lab packages), and
  Jupyter's `.ipynb_checkpoints/` folders are ignored by git.
- Week 2 lesson: Windows PowerShell commands beside every curl command, Swagger accepted for
  the API calls, and clearer wording on what to paste in the pull request.
