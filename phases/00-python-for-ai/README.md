# Phase 0 · Python for AI Engineers

## Goals

By the end of this Phase you can write idiomatic, typed Python the way AI codebases use it:

- typed data models and structural interfaces (dataclasses, enums, Protocols)
- lazy data pipelines (iterators and generators)
- decorators (retries with backoff, caching) and context managers (timing, atomic file writes)
- concurrent I/O with `asyncio` (bounded fan-out, timeouts, fallbacks)
- vectorized NumPy: shapes and broadcasting, pairwise similarity, masking and fancy indexing

You can also read pytest and Hypothesis tests fluently. Every later Phase depends on that.

## Calibration

These were the answers that set this Phase's depth: no prior knowledge of generators, broadcasting, dataclasses, Protocols, decorators with arguments, or asyncio. So every Exercise starts with a short **Concept** section, the topics are split into 9 small Exercises, and every Exercise has staged Hints.

## Reading List

| When | Resource | Free? |
|---|---|---|
| Before | pytest: [Get Started](https://docs.pytest.org/en/stable/getting-started.html), [How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | ✅ |
| Before | Hypothesis: [Quickstart](https://hypothesis.readthedocs.io/en/latest/quickstart.html) | ✅ |
| Before Ex 07 | Nicolas Rougier, [*From Python to NumPy*](https://www.labri.fr/perso/nrougier/from-python-to-numpy/), ch. 2–3 | ✅ |
| Before Ex 07 | NumPy user guide: [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html), [Indexing on ndarrays](https://numpy.org/doc/stable/user/basics.indexing.html) | ✅ |
| During | Jake VanderPlas, [*Python Data Science Handbook*](https://jakevdp.github.io/PythonDataScienceHandbook/), ch. 2 (NumPy) | ✅ |
| During | Luciano Ramalho, *Fluent Python* (2nd ed.), ch. 5, 8, 9, 13, 17, 18, 19–21 | ❌ optional |

Each Exercise's `README.md` links the exact docs section for its topic.

## Build Sources

NumPy docs, Rougier, VanderPlas, the Python `typing`/`asyncio`/`contextlib` docs, and the Reference Repo's Phase 00 and `practice/` folder. All free.

## Exercises

Work in order; each builds on the previous ones.

| # | Exercise | You build |
|---|---|---|
| 01 | [Typed models](exercises/01-typed-models) | `Role`, `Message`, `Conversation`: validated chat messages |
| 02 | [Protocols](exercises/02-protocols) | a `Tokenizer` Protocol and two tokenizers that satisfy it structurally |
| 03 | [Generators](exercises/03-generators) | `batched`, a lazy `read_jsonl`, and `chunk_text` for RAG |
| 04 | [Decorators](exercises/04-decorators) | `count_calls`, `retry` with backoff, `memoize` |
| 05 | [Context managers](exercises/05-context-managers) | `Timer`, `temporary_attr`, `atomic_write` |
| 06 | [asyncio](exercises/06-asyncio) | bounded concurrent `fetch_all`, `with_fallback`, async `abatched` |
| 07 | [Shapes and broadcasting](exercises/07-broadcasting) | 16 shape predictions, then broadcasting functions |
| 08 | [Vectorize it](exercises/08-vectorize) | memory-safe pairwise distances, cosine similarity, k-NN |
| 09 | [Indexing and masking](exercises/09-indexing-masking) | `top_k`, `padding_mask`, `masked_mean`, `gather_rows`, `scatter_add` |

## Workflow per Exercise

1. Read the Exercise's `README.md`: Concept, then Instructions.
2. Run its tests and watch them fail: `uv run pytest phases/00-python-for-ai/exercises/01-typed-models`
3. Fill in `solution.py` until everything is green. Run a single test with `-k name`, and stop at the first failure with `-x`.
4. Stuck? Open `hints.md` one hint at a time, or ask for a review.
5. Commit your solution.

The Phase is done when `uv run pytest phases/00-python-for-ai` is all green.
