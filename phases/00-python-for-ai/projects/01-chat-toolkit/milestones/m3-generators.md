# M3 · Generators

Training data and document collections are often too large to load at once, and an LLM reply arrives piece by piece. Generators handle both: they produce items lazily, one at a time, and only when asked. Here you build three lazy helpers that a RAG pipeline needs: batching, reading JSON Lines files, and chunking text.

## Concept

### 1. Iterables and iterators, again

An **iterable** is anything you can loop over (`list`, `str`, `dict`, a file). An **iterator** is the object that actually produces the items: `next(it)` returns the next one and raises `StopIteration` when there are none left. `iter(iterable)` gives you a fresh iterator. An iterator is also iterable (`iter(it) is it`), but it is **one-shot**: once consumed, it stays empty.

```python
it = iter([1, 2, 3])
list(it)        # [1, 2, 3]
list(it)        # []: already consumed
```

`for x in thing:` is exactly `it = iter(thing)` followed by `next(it)` until `StopIteration`.

### 2. Generator functions

A function that contains `yield` is a **generator function**. Calling it runs *none* of its body. Instead it returns a generator, a kind of iterator. Each `next()` runs the body up to the next `yield`, hands that value out, and pauses there with all its local variables intact:

```python
def count_up(n: int):
    print("start")
    for i in range(n):
        yield i               # pause here, hand `i` to the caller
    print("done")

g = count_up(2)               # prints NOTHING: no code has run yet
next(g)                       # prints "start", returns 0
next(g)                       # returns 1
next(g)                       # prints "done", then raises StopIteration
list(count_up(2))             # [0, 1]; list() calls next() until StopIteration
```

TS has the same thing: `function*` and `yield`. In Python they are everywhere, because most of the standard library takes and returns iterators.

The type of a generator that yields `int` is written `Iterator[int]` (from `collections.abc`).

### 3. Laziness

*Lazy* means work happens only when the next item is requested. A lazy pipeline can run over an infinite stream, or over a file larger than memory, because it only ever holds one item:

```python
import itertools

def squares(numbers):
    for n in numbers:
        yield n * n

evens = (n for n in itertools.count() if n % 2 == 0)   # a generator *expression*: infinite
first = list(itertools.islice(squares(evens), 3))      # [0, 4, 16]; only 3 items ever computed
```

`itertools.islice(it, k)` takes up to `k` items from an iterator, starting from wherever it currently is.

### 4. The catch: errors are lazy too

Because nothing in a generator function runs at call time, neither does validation:

```python
def repeat(word: str, times: int):
    if times < 0:
        raise ValueError("times must be >= 0")
    for _ in range(times):
        yield word

r = repeat("hi", -1)          # no error yet!
next(r)                       # ValueError only now
```

Sometimes that is what you want (a missing file should fail when you start reading it). Sometimes you want bad *arguments* to fail immediately, at the call site. The Instructions say which one each function needs.

### 5. `with` inside a generator

A `with open(...) as f:` block inside a generator function opens the file on the first `next()` and closes it when the loop inside finishes. M4 explains `with` in depth. For now it means "open, and close automatically afterwards".

### 6. Chaining exceptions

When you catch one exception and raise a clearer one, use `raise NewError(...) from err`. The traceback then shows both, as "The above exception was the direct cause of...".

## Learn

- [Real Python: How to Use Generators and yield in Python](https://realpython.com/introduction-to-python-generators/).
- [Functional Programming HOWTO, "Iterators" and "Generators"](https://docs.python.org/3/howto/functional.html#iterators): a tutorial-style section of the docs.
- *Fluent Python* ch. 17 if you have it.

## Reference

[`itertools`](https://docs.python.org/3/library/itertools.html), [`json`](https://docs.python.org/3/library/json.html), [JSON Lines](https://jsonlines.org/).

## Instructions

Implement in `chat_toolkit/text.py`. Every function returns an **iterator** that is lazy as described.

### `batched(iterable, n) -> Iterator[list[T]]`
Groups items into lists of length `n`. The last list may be shorter, and empty lists are never yielded.
- `n < 1` raises `ValueError` **at the moment `batched(...)` is called**, before any iteration.
- Lazy: producing one batch consumes at most `n` items from the source. Works on infinite iterables.
- `itertools.batched` may not be used.

### `read_jsonl(path) -> Iterator[dict]`
Yields one parsed object per line of a [JSON Lines](https://jsonlines.org/) file at `path` (a `str` or `pathlib.Path`).
- The file is UTF-8, as JSON Lines requires, whatever the machine's default encoding is.
- Lines that are empty or contain only whitespace are skipped.
- A line that is not valid JSON, or whose JSON is not an object (for example `[1, 2]` or `3`), raises `ValueError` whose message contains `line N`, where `N` is the 1-based line number in the file.
- Lazy: an invalid line only raises when iteration reaches it, so the valid lines before it are yielded first. Opening the file happens on first iteration. A missing file raises `FileNotFoundError` on the first `next()`, not at call time.
- The file is closed once the iterator is exhausted.

### `chunk_text(text, size, overlap=0) -> Iterator[str]`
Splits `text` into windows of `size` characters, where consecutive windows share `overlap` characters. This is the classic first step of a RAG pipeline: documents are chunked before they are embedded.
- Windows start at offsets `0, step, 2*step, ...` where `step = size - overlap`, and each is `text[start:start + size]`.
- Stop after the first window that reaches the end of the text, so no window lies entirely inside the previous one. The last window may be shorter than `size`.
- Empty text yields nothing.
- `size < 1`, `overlap < 0` or `overlap >= size` raises `ValueError` **at call time**.
- Lazy: a window is sliced from `text` only when it is requested.

Example: `list(chunk_text("abcdefgh", 4, 1)) == ["abcd", "defg", "gh"]`.

### Optional: revisit M2
Now that you know generators, `FakeClient.stream` and `EchoClient.stream` can be written as generators too. The M2 tests must still pass.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m3_text.py
```

When it's green, ask for a Review.
