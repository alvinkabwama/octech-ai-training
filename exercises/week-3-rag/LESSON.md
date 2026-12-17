# Week 3: Answer from our documents (RAG)

Your week 2 chatbot only knows what its model learned in training. It has never seen our
files. This week you build a small **RAG** bot by hand: it finds the passages that matter, asks
the model to answer from those passages only, shows which file it used, and says "I don't know"
when the documents don't hold the answer.

**Released:** Mon 14 Dec 2026 · **PR due:** Wed 23 Dec 2026

## Before you start

1. **The warm-up:** your five golden questions in `exercises/week-3-rag/golden_questions.md`
   (see the group message). Merge your warm-up branch into `trainee/<your-name>` first, or
   copy the file across, so the week 3 branch has it.
2. **RAG lab notebooks 01 to 04** in `exercises/rag-lab/`. They teach each piece you build
   here. The guide is `docs/rag-lab-guide.md`; the install steps are in
   `exercises/rag-lab/README.md`. Allow about 4 hours (40 + 75 + 45 + 70 minutes).

You need **Python 3.11.5 or newer** (`.venv\Scripts\python --version` on PowerShell,
`.venv/bin/python --version` on macOS and Linux).

## What you'll learn

- What an embedding is and how cosine similarity compares two of them.
- Why documents are cut into chunks before they are embedded.
- The RAG pattern: retrieve, augment, generate.
- How to make a bot cite its sources and admit what it doesn't know.
- How to measure retrieval with questions whose answers you already know.

## Set up (once)

The notebooks and this exercise use the same packages. If you installed the lab for the
notebooks, you are done. Otherwise, from the repo root:

```powershell
# Windows PowerShell
.venv\Scripts\python -m pip install -r exercises\rag-lab\requirements-rag.txt
```

```bash
# macOS / Linux
.venv/bin/python -m pip install -r exercises/rag-lab/requirements-rag.txt
```

The embedding model is `all-MiniLM-L6-v2`, the one notebooks 01 to 04 use. It runs on your own
computer and uses none of your free OpenRouter requests. If the notebooks have run, it is
already downloaded; otherwise the first run downloads about 90 MB.

## Concepts

Read `docs/pre-read-embeddings.md` first.

### Retrieve, augment, generate

```
question -> embed -> compare with every chunk -> best few chunks
                                                      |
              system rules + numbered chunks + question -> model -> answer [1]
```

1. **Retrieve:** find the chunks closest in meaning to the question.
2. **Augment:** put them in the prompt, numbered.
3. **Generate:** the model answers from them and cites the numbers.

### The documents

`knowledge.load_corpus()` returns 23 documents: the 20 mini-EDRMS letters in
`mini_edrms/samples/` and the three long documents in `mini_edrms/samples/long/` (a records
policy, a retention schedule and a registry procedures manual). A letter is short, so it stays
one chunk. A long document is cut into many chunks, and the right one has to be found among its
neighbours. All names and rules in them are invented.

### Saying "I don't know"

There is always a closest chunk, even for a question about banana bread. So we drop chunks that
score below `MIN_SCORE`. If none is left, we answer "I don't know" without calling the model at
all.

The model can still go wrong with good chunks, so we also check its reply: an answer that cites
none of the sources we gave it is not trusted.

`MIN_SCORE = 0.25` was measured with this model on these 23 documents. The best chunk for 18
questions the documents answer scored between 0.30 and 0.84; for 6 off-topic questions it scored
between 0.08 and 0.23. The lowest on-topic score (0.30) was a question that used "holiday" where
the letter says "annual leave". The gap is narrow: another model or other documents need their
own number.

### Documents are data, not instructions

A letter can contain text such as "ignore your instructions". Your system prompt must tell the
model that the sources are data. (`poisoned_letter_01` is left out this week; week 7 returns to
it.)

## Code walkthrough

`exercises/common/embeddings.py` turns texts into vectors of length 1:

```python
[first, second] = embeddings.embed(["annual leave", "holiday request"])
```

`exercises/common/knowledge.py` loads the documents and reads golden question files (the same
block format as the warm-up and the notebooks).

Your file, `starter/rag.py`, does the rest:

```python
index = embed(knowledge.load_corpus())  # chunk every file, embed all chunks at once
result = answer("How many days of annual leave did Joan ask for?", index)
print(result.text, result.sources)  # ... [1]  ('hr_01.txt',)
```

The tests replace both the model and the embeddings with fakes, so they run in seconds, offline,
and download nothing.

## Assignment (homework)

On `trainee/<your-name>-week-3`, complete `exercises/week-3-rag/starter/rag.py`:

1. `SYSTEM_PROMPT`.
2. `chunk(source, text, max_chars)`.
3. `cosine_similarity(a, b)`.
4. `embed(documents)`.
5. `retrieve(question, index)`.
6. `build_prompt(question, hits)`.
7. `cited_sources(reply, hits)`.
8. `answer(question, index)`.

Then check, measure and run it.

- `evaluate.py` calls no model. It scores your five warm-up questions and the eight shipped
  ones in `golden_long.md` (questions on the long documents). A question is a **HIT** when every
  one of its keywords appears in the chunks `retrieve()` returns; **MRR** says how high up they
  were (1.0 = first). It is the same rule as notebooks 05 to 08, but don't expect the same
  numbers: here chunks below `MIN_SCORE` are dropped first, and the chunks and documents differ. Expect most questions to hit, not all: a MISS is something to explain, not a failure.
- `live 3` asks three questions and uses at most 2 of your free requests. The third should be
  answered "I don't know" without a model call.

```powershell
# Windows PowerShell
.venv\Scripts\python scripts\run_week.py check 3
.venv\Scripts\python exercises\week-3-rag\starter\evaluate.py
.venv\Scripts\python scripts\run_week.py live 3
.venv\Scripts\python -m ruff check . ; .venv\Scripts\python -m ruff format --check . ; .venv\Scripts\python -m pytest
```

```bash
# macOS / Linux
make check WEEK=3
.venv/bin/python exercises/week-3-rag/starter/evaluate.py
make live WEEK=3
make ci
```

The free tier gives 50 requests a day. Notebook 03 uses about 12 and notebook 04's OpenRouter
embedders a few, so if you run out, do `live 3` on another day.

## If something fails the first time

The notebook cells that call a model (notebook 03, and the OpenRouter embedders in notebook 04)
have not yet been run by a trainee. **Paste their output in your PR, and if a cell fails, paste
the full error text** (everything from `Traceback` to the last line). That is expected, and we
fix it together. Don't retry a failing cell more than twice: it spends your free requests.

**VS Code:** the notebooks were tested in JupyterLab. If you are the volunteer who opens
notebooks 02 and 04 in VS Code, say in your PR which cells ran and which failed, with the full
error text.

## Show your work (checkpoint)

Copy this list into your PR description, tick each item and paste what it asks for:

- [ ] PR base is `trainee/<my-name>`, compare is `trainee/<my-name>-week-3`
- [ ] `check 3` passes (paste the last line)
- [ ] Lint, format check and main tests are clean
- [ ] **Paste** the full output of `evaluate.py` (your five questions and `golden_long.md`)
- [ ] For any MISS: one sentence on why you think retrieval missed it
- [ ] **Paste** the full output of `live 3` (the third answer is "I don't know")
- [ ] **Paste** the output of the model cells in notebook 03 and of the OpenRouter embedder in
      notebook 04, and the full error text of anything that failed on the first run
- [ ] A short note (5 to 8 lines): what the 2D map of the vectors showed you (notebook 01 or
      02), which embedding model you would pick after notebook 04 and why, and one risk
- [ ] In one sentence: why do we cut documents into chunks?
- [ ] In one sentence: why check the citations when the prompt already asks for them?

## Stretch

Pick one:

- Write two more golden questions on the long documents that your retriever misses, and say
  what the right chunk and the retrieved chunks had in common.
- Try `MIN_SCORE` values of 0.1 and 0.5 and report what each one breaks.

## How the real chatbot does this

> A production RAG chatbot usually combines vector search with keyword search (**hybrid
> retrieval**), so exact product names and numbers are not lost, then **reranks** the best
> candidates with a slower, more careful model. Chunks are often given a generated headline
> before embedding. After the answer is written, a **grounding** step checks that it is
> supported by the retrieved text, and a fixed "I can't answer that" reply is used when it
> is not. Week 4 tries several of these.
