# 0002: Long mini-EDRMS documents are kept apart from the labelled samples

Date: 5 December 2026. Status: proposed (accepted when the pull request is merged).

## Context

The mini-EDRMS letters are a few lines each, so the way they are chunked makes no difference.
The RAG weeks need some longer text. The 21 labelled samples are used by tests that expect four
per category, an image for each file and byte-for-byte output from `build_samples.py`.

## Options

1. Add the long documents to `build_samples.py` and `labels.csv`, with images.
2. Put text files in `mini_edrms/samples/long/`, with their own loader and no labels.

## Decision

Option 2. Three invented documents (records policy, procedures manual, retention schedule), text
only, loaded by `rag_lab.corpus.load_mini_edrms_long`.

## Consequences

- The labelled set, its tests and later accuracy exercises are unchanged.
- The long documents cannot be uploaded to the app as images, and no notebook loads them yet.
- They are edited by hand; a test checks their length and that they are marked as fictional.
