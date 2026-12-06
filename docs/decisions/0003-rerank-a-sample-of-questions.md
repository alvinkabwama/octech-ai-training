# 0003: Notebooks 07 and 08 rerank a sample of questions by default

Date: 5 December 2026. Status: proposed (accepted when the pull request is merged).

## Context

The cross-encoder takes about 1.6 seconds a question on a laptop CPU. Reranking all 150 test
questions made notebooks 07 and 08 take 8 to 9 minutes, and trainees' laptops may be slower. The
review asked that no notebook take more than 5 minutes by default.

## Options

1. Keep all 150 questions and warn that the cells are slow.
2. Rerank a fixed, seeded sample of 50 questions, with one setting to run all 150.
3. Shorten the shortlist from 20 chunks, or use a smaller reranker.

## Decision

Option 2. `rag_lab.evaluate.sample_indices` picks the same questions every time.
`RERANK_QUESTIONS = 50` in each of the two notebooks controls it. Rows that are compared with the
reranker are scored on the same sample. Option 3 would change what is being taught.

## Consequences

- Scores from 07 and 08 by default are on 50 questions and differ from the 150-question scores in
  earlier notebooks. One question is worth 2 points of hit rate, so small gaps mean little.
- Some question categories have only a few questions in the sample.
