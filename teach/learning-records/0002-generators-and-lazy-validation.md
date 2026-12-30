# Generators, laziness and call-time validation

The learner can write generator functions and knows that a `yield` makes the whole body lazy, including its `raise`. They use the pattern "validate in a normal function, return a private generator" when errors must happen at call time (`batched`, `chunk_text`), and keep `open` inside the generator when they must happen lazily (`read_jsonl`).

**Evidence:** Project 1 Milestone 3 passed Review on 2026-12-29 (136/136 tests), including rewriting both M2 `stream` methods as generators that reuse `complete`.

**Implications:** `@contextmanager` can build directly on this: "the code paused at `yield` while the `with` block runs" is the only new idea.
