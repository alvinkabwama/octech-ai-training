# 0004: Week 3 uses the lab's embedding library and documents, with no vector database

Date: 9 December 2026. Status: proposed (accepted when the pull request is merged).

## Context

Weeks 3 and 4 follow the RAG lab notebooks (ADR 0001), which use sentence-transformers and the
model `all-MiniLM-L6-v2`, installed from `exercises/rag-lab/requirements-rag.txt`. An earlier,
never-merged draft of week 3 used fastembed in a second requirements file. The design spec named
ChromaDB, whose latest release on PyPI (1.5.9, checked 5 December 2026) listed several known
vulnerabilities with no fixed version. The letters in `mini_edrms/samples/` are one short
paragraph each, so chunking shows nothing on them; ADR 0002 added three long documents for that.

Measured on a Windows laptop (5 December 2026): embedding 210 chunks took 6.9 s with fastembed and
7.2 s with sentence-transformers. fastembed installs about 173 MB; the whole lab environment is
about 1.6 GB, mostly PyTorch, but a trainee has it already from the notebooks.

## Options

1. fastembed for the exercise, sentence-transformers for the notebooks (two libraries, two copies of
   the model, two requirements files).
2. sentence-transformers for both, one requirements file.
3. OpenRouter embedding models: they spend the free daily requests and need a network.

For the documents: the letters only; the letters plus three invented FAQ files; or the letters
plus the three long documents.

## Decision

Option 2, decided by the trainer on 9 December 2026. `exercises/common/embeddings.py` is a thin
wrapper that imports sentence-transformers on first use, so the exercise tests (which use a fake
embedder) never load PyTorch. Trainees store vectors in a plain Python list and write cosine
similarity and the search themselves; no vector database in the exercise (notebook 02 shows
Qdrant). The corpus is the 20 letters plus the three long documents; the poisoned letter stays
out until week 7. Golden questions use the lab's block format and its keyword rule for a hit.

## Consequences

- One library, one model download and one requirements file for notebooks and exercises.
- Python 3.11.5 or newer is needed for the exercise, as for the lab.
- `MIN_SCORE = 0.25` was re-measured on this corpus (9 December 2026): the best chunk for 18
  answerable questions scored 0.30 to 0.84, and for 6 off-topic questions 0.08 to 0.23. The
  margin is narrow; a change of model or documents needs a new measurement.
- The reference solution hits 7 of the 8 shipped long-document questions, which leaves room
  for week 4 to show an improvement.
- The index is rebuilt on every run (83 chunks), which is fine at this size.
