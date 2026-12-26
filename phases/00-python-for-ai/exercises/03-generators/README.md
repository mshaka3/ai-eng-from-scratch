# 03 · Generators

Training data and documents are often too large to load at once. Generators process them lazily: one item at a time, and only when it is asked for.

## Concept

- An **iterable** is anything you can loop over. An **iterator** is the object that produces the items one by one through `next(it)` and raises `StopIteration` when it is done. `iter(iterable)` gives you an iterator.
- A **generator function** is a function containing `yield`. Calling it runs *none* of its body: it returns a generator, a kind of iterator. Each `next()` runs the body up to the next `yield`.
- *Lazy* means work happens only when the next item is requested. A lazy pipeline can run over an infinite stream, or over a file larger than memory.
- The `itertools` module has building blocks for iterators (`islice`, `count`, `chain`, ...).

Read: [Functional Programming HOWTO, "Iterators" and "Generators"](https://docs.python.org/3/howto/functional.html#iterators) and the [`itertools` docs](https://docs.python.org/3/library/itertools.html). *Fluent Python* ch. 17 if you have it.

## Instructions

Implement in `solution.py`. Every function returns an **iterator** that is lazy as described.

### `batched(iterable, n) -> Iterator[list[T]]`
Groups items into lists of length `n`. The last list may be shorter, and empty lists are never yielded.
- `n < 1` raises `ValueError` **at the moment `batched(...)` is called**, before any iteration.
- Lazy: producing one batch consumes at most `n` items from the source. Works on infinite iterables.
- `itertools.batched` may not be used.

### `read_jsonl(path) -> Iterator[dict]`
Yields one parsed object per line of a [JSON Lines](https://jsonlines.org/) file at `path` (a `str` or `pathlib.Path`).
- Lines that are empty or contain only whitespace are skipped.
- A line that is not valid JSON, or whose JSON is not an object (for example `[1, 2]` or `3`), raises `ValueError` whose message contains `line N`, where `N` is the 1-based line number in the file.
- Lazy: an invalid line only raises when iteration reaches it, so the valid lines before it are yielded first. Opening the file happens on first iteration. A missing file raises `FileNotFoundError` on the first `next()`, not at call time.
- The file is closed once the iterator is exhausted.

### `chunk_text(text, size, overlap=0) -> Iterator[str]`
Splits `text` into windows of `size` characters, where consecutive windows share `overlap` characters. This is the classic first step of a RAG pipeline.
- Windows start at offsets `0, step, 2*step, ...` where `step = size - overlap`, and each is `text[start:start + size]`.
- Stop after the first window that reaches the end of the text, so no window lies entirely inside the previous one. The last window may be shorter than `size`.
- Empty text yields nothing.
- `size < 1`, `overlap < 0` or `overlap >= size` raises `ValueError` **at call time**.

Example: `list(chunk_text("abcdefgh", 4, 1)) == ["abcd", "defg", "gh"]`.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/03-generators
```
