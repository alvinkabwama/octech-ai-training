# Pre-read: embeddings, chunking and cosine similarity

Ten minutes before week 3 (RAG).

## Why we need them

A model only knows what it was trained on. It has never seen our documents. **RAG**
(retrieval-augmented generation) finds the passages that matter for a question, puts them
in the prompt and asks the model to answer from those passages only.

## Embeddings

An **embedding** is a list of numbers that stands for the meaning of a text. Texts that mean
similar things get similar lists, even when they share no words:

- "I apply for 14 days of annual leave" and "How long is Joan's holiday?" are close.
- "I apply for 14 days of annual leave" and "Supply of 50 archive boxes" are far apart.

A small model that runs on your own laptop makes the numbers. It costs none of your free
OpenRouter requests.

## Cosine similarity

To compare two lists we measure the angle between them:

    similarity = (a . b) / (length of a x length of b)

`a . b` means: multiply the numbers pair by pair and add them up. The result is near 1 when
the texts point the same way and near 0 when they are unrelated. Example with two numbers
each: `[1, 0]` and `[1, 0]` give 1; `[1, 0]` and `[0, 1]` give 0.

## Chunking

One long document squeezed into one list of numbers becomes a blur. So we cut documents into
**chunks**, small passages about one thing, and embed each chunk. Too small and a chunk loses
its context; too large and the one sentence you want is buried.

## Saying "I don't know"

The closest chunk is not always a good one. If nothing scores well enough, a trustworthy bot
says it does not know instead of guessing.

## Further reading

- <https://en.wikipedia.org/wiki/Cosine_similarity>
- <https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2> (a small embedding model)

## Warm-up question to think about

Pick any file in `mini_edrms/samples/`. Which question would a colleague ask that it
answers, using none of the same words?
