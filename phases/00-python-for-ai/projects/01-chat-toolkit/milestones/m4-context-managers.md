# M4 · Context managers

Timing a model call, and saving a conversation so a crash can't leave a half-written file, follow the same pattern: set something up, run a block of code, and *always* clean up, even if the block raised. In Python that pattern is the `with` statement. Here you build a timer, a crash-safe file writer, and conversation saving and loading on top of them.

## Concept

### 1. What `with` does

```python
with open("notes.txt", "w") as f:
    f.write("hi")
# the file is closed here, even if f.write raised
```

`with X as y:` is roughly this TS:

```ts
const y = X.enter()
try { /* the block */ } finally { X.exit() }
```

(TS 5.2's `using` declarations are the same idea.) Precisely:

1. Python calls `X.__enter__()`, and its return value becomes `y`.
2. The block runs.
3. Python calls `X.__exit__(exc_type, exc, tb)`. It always does, including when the block raised. If the block raised, the three arguments describe the exception (its class, the exception object and the traceback). Otherwise all three are `None`.
4. If `__exit__` returns something truthy, the exception is **suppressed** (swallowed). Returning `None` (the default when a function has no `return`) lets it propagate.

### 2. A class-based context manager

```python
class Announce:
    def __enter__(self):
        print("enter")
        return "resource"                 # becomes `r` below

    def __exit__(self, exc_type, exc, tb):
        print("exit", exc_type)           # runs even if the block raised
        # no return → None → the exception (if any) propagates

with Announce() as r:
    print(r)                              # enter / resource / exit None

with Announce():
    1 / 0                                 # enter / exit <class 'ZeroDivisionError'>, then the error
```

`__enter__` often returns `self`, so that `with Thing() as t:` gives you the object itself to inspect afterwards.

### 3. A generator-based context manager

Writing a class with two dunder methods is verbose. `@contextlib.contextmanager` builds a context manager from a generator function instead. The code before `yield` is setup, the yielded value is what `as` binds, and the code after `yield` is cleanup:

```python
from contextlib import contextmanager

@contextmanager
def announce(name: str):
    print("enter", name)
    try:
        yield name.upper()                # the block runs while we're paused here
    finally:
        print("exit", name)               # runs even if the block raised

with announce("db") as n:
    print(n)                              # enter db / DB / exit db
```

If the block raises, the exception is re-raised **at the `yield`**, so without the `try`/`finally` the cleanup line would never run. If you need to do something *only* on failure, use `except BaseException:` and re-raise with a bare `raise` (BaseException also covers Ctrl+C and similar, which you'd want cleaned up too).

### 4. Atomic writes

Writing a file in place is not atomic. If the program crashes halfway, the file is left half-written: the old content is gone and the new content is incomplete. For a saved conversation or a model checkpoint, that's data loss.

The standard fix:

1. Write everything to a **temporary file in the same directory**.
2. When it's complete, rename it over the target with `os.replace(tmp, target)`.

A rename within one filesystem is atomic: anyone reading the target sees either the complete old file or the complete new one, never a mix. It has to be the *same directory* because a temp file in `/tmp` may be on a different filesystem, and then the "rename" turns into a copy, which isn't atomic. If the block fails, delete the temp file and leave the target alone.

The `tempfile` module creates uniquely named temporary files; `pathlib.Path(p).parent` is the directory of `p`.

### 5. Text vs. binary files

`open(path, "w", encoding="utf-8")` gives a text file you write `str` to. `open(path, "wb")` gives a binary file you write `bytes` to, and binary mode takes no `encoding`.

## Learn

- [Real Python: Context Managers and Python's with Statement](https://realpython.com/python-with-statement/).
- *Fluent Python* ch. 18 if you have it.

## Reference

[`contextlib`](https://docs.python.org/3/library/contextlib.html), [`tempfile`](https://docs.python.org/3/library/tempfile.html), [`os.replace`](https://docs.python.org/3/library/os.html#os.replace), and the "With Statement Context Managers" section of the [data model reference](https://docs.python.org/3/reference/datamodel.html#with-statement-context-managers).

## Instructions

Implement in `chat_toolkit/storage.py`. No context manager here may suppress exceptions: any exception raised inside the `with` block must propagate unchanged.

### `class Timer(clock=time.perf_counter)`
A **class-based** context manager, meaning it defines `__enter__` and `__exit__` itself. You'll use it to measure model latency.
- `with Timer() as t:` binds `t` to the `Timer` instance.
- `t.elapsed` is `None` before the block finishes. After it, `elapsed` is `clock()` at exit minus `clock()` at entry, and that holds even if the block raised.
- `clock` is a zero-argument callable returning seconds as a `float`. It is called exactly twice per `with`: once on entry, once on exit.
- The same `Timer` can be used again. Entering it resets `elapsed` to `None` and measures afresh.

### `atomic_write(path, mode="w", encoding="utf-8")`
A **generator-based** context manager (built with `@contextlib.contextmanager`) that yields an open file object to write to.
- The data is written to a temporary file **in the same directory** as `path`. When the block finishes normally, the temporary file atomically replaces `path`.
- While the block runs, `path` is untouched: it keeps its old content, or does not exist if it did not exist before.
- If the block raises, `path` keeps its old content (or stays nonexistent), the temporary file is removed, and the exception propagates.
- In every case, no extra files are left in the directory afterwards, and the yielded file is closed. That includes the final replace failing (for example because `path` is a directory): its error propagates, and the temporary file is removed.
- `mode` is `"w"` (text, using `encoding`) or `"wb"` (binary, `encoding` ignored). Any other mode raises `ValueError` before any file is created.
- `path` may be a `str` or a `pathlib.Path`.

### `save_conversation(conversation, path)`
Saves a `Conversation` as JSON Lines: one line per message, each line a JSON object `{"role": ..., "content": ...}` exactly as in `to_api()`, every line ending with `"\n"`. An empty conversation gives an empty file.
- The file is written through `atomic_write`, so a crash can never leave a half-saved conversation.
- `path` may be a `str` or a `pathlib.Path`. An existing file is replaced.

### `load_conversation(path) -> Conversation`
Reads a file written by `save_conversation` back into an equal `Conversation`, using your M1 and M3 code.
- Blank lines are skipped. Invalid JSON raises `ValueError` mentioning the line number, and every rule of `Conversation.add` applies (unknown roles, misplaced system messages, missing keys).
- A missing file raises `FileNotFoundError`.

`load_conversation` after `save_conversation` must give back an equal conversation, for any content, including newlines, quotes and non-ASCII text.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m4_storage.py
```

When it's green, ask for a Review.
