# P3 · Vector search

Every RAG system, recommendation engine and semantic search box has the same core: turn things into vectors, compare a query vector with all of them, and return the best few. In this Project you build that core from scratch in NumPy:

- documents → TF-IDF vectors
- cosine similarity and pairwise distances
- a searchable `VectorIndex` and k-NN classification
- padded token batches → sentence embeddings with masked pooling

The skills are the ones every later Phase uses: predicting shapes, broadcasting, vectorizing instead of looping, indexing and masking. In Phase 7 you'll put a real embedding model and a vector database in place of these pieces, and you'll know what they do inside.

## Milestones

Work in order. Each Milestone file teaches the idea it needs (Concept, Learn), then says what to build (Instructions).

| # | Milestone | You build | Tests |
|---|---|---|---|
| M1 | [Arrays, shapes and broadcasting](milestones/m1-broadcasting.md) | 16 shape predictions; `build_vocab`, `bag_of_words`, `tfidf`, `normalize_rows` | `test_m1_broadcasting.py` |
| M2 | [Similarity](milestones/m2-similarity.md) | memory-safe `cosine_similarity`, `pairwise_sq_distances` | `test_m2_similarity.py` |
| M3 | [Search](milestones/m3-search.md) | `top_k`, `knn_classify`, `VectorIndex` | `test_m3_search.py` |
| M4 | [Masks, padding and pooling](milestones/m4-masking.md) | `padding_mask`, `masked_mean`, `gather_rows`, `scatter_add`, `sentence_embeddings` | `test_m4_masking.py` |

Stuck? Each Milestone has a hints file next to it (`m1-hints.md`, ...). Open one hint at a time.

## Layout

```
vector_search/
  predictions.py   # M1 Part A
  embed.py         # M1: text -> vectors
  similarity.py    # M2
  search.py        # M3
  pooling.py       # M4
tests/             # one test file per Milestone
REVIEWS.md         # Review findings, appended after each Milestone
```

The files start as stubs that raise `NotImplementedError`. Later Milestones import your earlier functions, so keep earlier tests green.

## Run

```sh
# one Milestone
uv run pytest phases/00-python-for-ai/projects/03-vector-search/tests/test_m1_broadcasting.py
# the whole Project
uv run pytest phases/00-python-for-ai/projects/03-vector-search
# what the Review also runs
uv run ruff check phases/00-python-for-ai/projects/03-vector-search
uv run pyright phases/00-python-for-ai/projects/03-vector-search/vector_search
```

When a Milestone is green, ask for a Review (for example, "review P3 M1") before starting the next one.
