# RAG lab (weeks 3-4)

> **Python 3.11.5 or newer; check with `python --version`.** The lab runs in the repository's
> `.venv`, so also check that one (see [Setup](#setup)). Notebook 01 checks it for you.
> Tested on Windows only; **macOS and Linux installs are untested**.

Eight notebooks that teach RAG by letting you see it: vectors, chunks, a vector store, retrieval, and then four ways to improve it.

| Week | Notebook | You learn |
|---|---|---|
| 3 | 01_vectors_and_embeddings | what an embedding is; cosine similarity; 2D/3D maps |
| 3 | 02_chunks_and_vector_store | chunking, storing vectors (numpy then Qdrant), searching; how an HNSW index keeps search fast |
| 3 | 03_simple_rag | the whole loop with a free OpenRouter model |
| 3 | 04_compare_embedding_models | MiniLM vs BGE vs free OpenRouter embedders, with scores; what dimensions cost |
| 4 | 05_better_chunking | recursive, semantic, titles, neighbours |
| 4 | 06_query_and_context_tricks | query rewriting, reverse HyDE, contextual retrieval (<=12 model calls) |
| 4 | 07_hybrid_search_and_reranking | BM25 + vectors, RRF, cross-encoder |
| 4 | 08_evaluate_your_rag | metrics, LLM judge, your golden questions, the write-up |

**Start with the guide:** [`docs/rag-lab-guide.md`](../../docs/rag-lab-guide.md).

## Setup

The lab uses the repository's own `.venv` (the one from the [main setup](../../README.md#setup)).
You need **Python 3.11.5 or newer** (3.12 recommended; check with `.venv\Scripts\python --version`,
macOS or Linux `.venv/bin/python --version`) and VS Code with the **Python** and **Jupyter**
extensions. All commands are run from the repository root.

Windows PowerShell:

```powershell
.venv\Scripts\python -m pip install -r exercises\rag-lab\requirements-rag.txt
code .
```

macOS or Linux:

```bash
.venv/bin/python -m pip install -r exercises/rag-lab/requirements-rag.txt
code .
```

Open a notebook in `exercises/rag-lab/notebooks/`, choose **Select Kernel**, then **Python
Environments**, then `.venv`. Run the cells from the top.

The install is large (it includes PyTorch), and the first run of a notebook downloads small
models from Hugging Face. Do both on a good connection.

Prefer JupyterLab to VS Code? It is installed too: `.venv\Scripts\python -m jupyterlab
exercises\rag-lab` (macOS or Linux: `.venv/bin/python -m jupyterlab exercises/rag-lab`).

Notebooks 03, 06 and 08, and the OpenRouter embedders in 04, use an OpenRouter key from the
repository's `.env` (`OPENROUTER_API_KEY`). Without one they still run and skip the model cells.

## How long it takes

On a laptop CPU, notebooks 02, 04 and 05 take about 4 to 5 minutes each, and a slower laptop takes
longer. Cells that take more than a minute say so just above them.

Reranking is the slowest step, so notebooks 07 and 08 score a **fixed, seeded sample of 50** of the
150 questions by default. Set `RERANK_QUESTIONS = 150` in the notebook to run them all.

## Check the lab code

```powershell
.venv\Scripts\python -m pytest exercises\rag-lab\tests
```

macOS or Linux: `.venv/bin/python -m pytest exercises/rag-lab/tests`. The tests use stand-in
embedders only.

## Running the notebooks offline

For checking that the notebooks run without downloading models, add this as a new cell at the top
of a notebook and run it first:

```python
import os

os.environ.update(RAG_EMBEDDER="offline", RAG_COMPARE="offline,hash", RAG_RERANKER="offline")
```

`offline` is a **stand-in**, not a real embedding model: it counts words (TF-IDF) and squeezes the
counts into a short vector. `hash` is cruder still, and the offline reranker is a simple stand-in
too. **Their numbers are not real**: use them to check that cells run, never to compare methods or
to draw a conclusion. Model cells still call the model if a key is set, so take the key out of
`.env` if you want no requests at all.

## Documents to search

- `data/insurellm/`: the knowledge base of a fictional insurer, with 150 test questions.
- `mini_edrms/samples/`: the 21 synthetic mini-EDRMS letters and forms.
- `mini_edrms/samples/long/`: three longer invented documents (a records policy, a procedures
  manual and a retention schedule), for trying chunking on text where it matters. Load them with
  `from rag_lab.corpus import load_mini_edrms_long`.

## Your own golden questions

Notebooks 05 and 08 also read `exercises/week-3-rag/golden_questions.md` if you have written it.
One block per question, one blank line between blocks (a table will not be read):

```text
question: Who moved to Plot 12 Sample Road?
answer: Lakeview Example Traders
source: correspondence_01.txt
keywords: Lakeview, Plot 12
```

`keywords` are words the right passage must contain. Leave the line out and the first three words
of the answer are used.

## Rules

- Never put real client data through free models: free endpoints may keep and train on what you send.
- Free tier is 20 requests a minute and 50 a day. Replies are cached in `data/cache/`, so rerunning is free.
- Compare OpenRouter embedders in notebook 04 only. Do not set `RAG_EMBEDDER` to an `openrouter:`
  model for notebooks 05 to 08: they embed the questions one request at a time and would use up the
  day's allowance.

Credits: see [NOTICE](NOTICE).
