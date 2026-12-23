# RAG lab guide (weeks 3 and 4)

Eight notebooks that teach **RAG** (Retrieval Augmented Generation): answering a question by first finding the right passages in your own documents and then asking a language model to answer from them. Read this page first, then do the notebooks in order.

## The whole RAG flow in one picture

```
BEFORE ANYONE ASKS (once, and again when documents change)
  documents ──► 1 CHUNK ──► 2 EMBED ──► 3 STORE
                passages     numbers       text + numbers + metadata

EVERY QUESTION
  question ──► 2 EMBED ──► 4 RETRIEVE ──► 5 AUGMENT ──► 6 GENERATE ──► answer + sources
                           closest        question and   language
                           passages       passages in    model
                                          one prompt

WHENEVER YOU CHANGE SOMETHING
  7 EVALUATE: run the same test questions again and compare the scores
```

1. **Chunk:** cut each document into short passages, so that one passage is about one thing.
2. **Embed:** a model turns a text into a **vector** (a list of numbers) so that texts with similar meaning get similar numbers. That list is an **embedding**.
3. **Store:** keep the passages, their vectors and their **metadata** (file, section, date) in a **vector store**.
4. **Retrieve:** find the passages whose vectors are closest to the question's vector.
5. **Augment:** put those passages into the prompt, with rules such as "use only this text".
6. **Generate:** the language model writes the answer, or says it does not know.
7. **Evaluate:** measure, with a fixed set of questions, whether the right passages come back and the answers are right.

## How this connects to the Octech chatbot platform and mini-EDRMS

The **Octech chatbot platform** you will work on later does the same seven steps at a larger scale. Its documents are split into chunks, a small model adds a headline and summary to each, and a search service holds them. A follow-up question is rewritten so that it makes sense on its own. Keyword and vector search are combined, the results are reranked, and only the best few passages reach the language model. When the documents do not cover a question, it can say it cannot answer or offer a person. What you learn here by hand is what you will read there as services.

**mini-EDRMS** is our small practice records system, with made-up letters. In these weeks you search its letters; in week 5 you put your RAG inside it. Letters are short, so some ideas that help long contracts will do little for them. Finding that out is part of the work. Three longer practice documents are in `mini_edrms/samples/long/` if you want to try chunking on them.

## Before you start

You need Python 3.11.5 or newer (3.12 recommended); check with `.venv\Scripts\python --version` (macOS or Linux: `.venv/bin/python --version`). Use the training repository's own environment and open the notebooks in VS Code (with the Jupyter extension). In Windows PowerShell, from the repository root:

```powershell
.venv\Scripts\python -m pip install -r exercises\rag-lab\requirements-rag.txt
code .
```

macOS or Linux:

```bash
.venv/bin/python -m pip install -r exercises/rag-lab/requirements-rag.txt
code .
```

Pick the `.venv` interpreter as the notebook kernel (full setup: [the lab README](../exercises/rag-lab/README.md)). Notebooks 03, 06 and 08 use an OpenRouter key from `.env` for their model cells; free keys allow 50 requests a day. **Never put real client data into a free model.**

Each notebook ends with a **Show your work** list. Copy it into your pull request, tick it and paste what it asks for.

## The eight notebooks

### 01 Vectors and embeddings (week 3, about 40 minutes)
**You learn:** what an embedding is; how **cosine similarity** scores two vectors (1 means the same direction); how to read a 2D map of sentences.
**Hand in:** your own search result, the mini-EDRMS map with three sentences, and a one-sentence definition.
**In real systems:** every document and every question goes through the same embedding model.

### 02 Chunks and the vector store (week 3, about 75 minutes)
**You learn:** why and how to chunk; how a vector store works (first by hand, then with the Qdrant database); how an **index** called **HNSW** keeps search fast by giving up a little accuracy.
**Hand in:** matching top results from both stores, your sentence on the trade, the HNSW table and the letter chunk count.
**In real systems:** stores keep text, vector and metadata together, so answers can be filtered and traced.

### 03 Simple RAG (week 3, about 45 minutes)
**You learn:** to build the whole loop; the difference between a model guessing and a model reading; how a strict prompt helps it admit it does not know.
**Hand in:** answers with and without retrieval, the retrieval table and your prompt.
**In real systems:** answers are traced to sources, and "I cannot answer" is a normal reply.

### 04 Comparing embedding models (week 3, about 70 minutes)
**You learn:** **hit rate** (how often the passages needed were found) and **MRR** (how high up they came); how models compare on the same test; what **dimensions** (the count of numbers) cost.
**Hand in:** your comparison table, the dimensions chart and your choice of model with one risk.
**In real systems:** changing the model means embedding everything again.

### 05 Better chunking (week 4, about 50 minutes)
**You learn:** to compare chunking methods with numbers; **semantic chunking** (cutting where the topic changes); adding titles and neighbouring chunks.
**Hand in:** your scoreboard, what moved the numbers, and your result on your own questions.
**In real systems:** chunks follow headings and tables, and are often given a title or summary.

### 06 Query and context tricks (week 4, about 50 minutes)
**You learn:** **query rewriting** (making a question search-friendly); indexing a chunk by the questions it answers; adding context to a chunk; what each costs in model calls.
**Hand in:** one before and after table, the call count and your verdict.
**In real systems:** follow-up questions in a chat are rewritten so that they stand alone.

### 07 Hybrid search and reranking (week 4, about 55 minutes)
**You learn:** **BM25** (keyword search) against vector search; merging two result lists; a **reranker**, a slower model that reorders a short list.
**Hand in:** the scoreboard with gains, the reranker's time, and your keyword examples.
**In real systems:** using keyword and vector search together is the usual starting point.

### 08 Evaluate your RAG (week 4, about 50 minutes)
**You learn:** to change one thing at a time against a fixed test; to use a model as a judge, and its limits; to write up what worked and what did not.
**Hand in:** both scoreboards and your "What moved the numbers" note. Notebooks 05 and 08 also score your own questions from `exercises/week-3-rag/golden_questions.md`.
**In real systems:** the question set is rerun after changes, and the scores are kept.

## Which assignment follows which notebook

| Do this | Then do this assignment | What it applies |
|---|---|---|
| The warm-up (no code) | `exercises/week-3-rag/golden_questions.md`: five questions of your own | reading mini-EDRMS, writing a test set |
| Notebooks 01, 02, 03, 04 | `exercises/week-3-rag/` (`rag.py`, `evaluate.py`, `live 3`, a short note) | chunk, embed, retrieve, answer with sources, "I don't know" |
| Notebooks 05, 06, 07 | `exercises/week-4-better-rag/` (released 23 December): two techniques, measured | chunking, query tricks, hybrid search, reranking |
| Notebook 08 | the week 4 note ("What moved the numbers") and a short ADR | evaluation |

## If a model cell fails

The cells that call a model (notebooks 03, 06 and 08) and the OpenRouter embedders in notebook 04
have not yet been run by a trainee, so a first-run failure is expected. Paste the output of those
cells in your pull request. If one fails, paste the full error text (from `Traceback` to the last
line) and say which notebook and cell. Don't retry it more than twice: the free limits are 20
requests a minute and 50 a day. The notebooks were tested in JupyterLab; if you use VS Code, say so
in your pull request.
