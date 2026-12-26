# 05 · Context managers

Timing a model call, patching config in a test, and saving a checkpoint so a crash can't corrupt it all follow the same pattern: set something up, run a block, and always clean up.

## Concept

- `with X as y:` calls `X.__enter__()` (its return value becomes `y`), runs the block, then calls `X.__exit__(exc_type, exc, tb)`. That last call happens even if the block raises. If the block raised, the three arguments describe the exception; otherwise they are all `None`.
- If `__exit__` returns a truthy value, the exception is **suppressed**. Return `None` or `False` to let it propagate.
- `@contextlib.contextmanager` builds a context manager from a generator function. The code before `yield` is setup, the yielded value is `y`, and the code after is cleanup. An exception in the block is re-raised *at the `yield`*.
- Writing a file in place is not atomic: a crash halfway leaves a half-written file. The standard fix is to write a temporary file in the same directory, then `os.replace` it over the target. A rename within one filesystem is atomic.

Read: [`contextlib`](https://docs.python.org/3/library/contextlib.html), and the "With Statement Context Managers" section of the [data model reference](https://docs.python.org/3/reference/datamodel.html#with-statement-context-managers). *Fluent Python* ch. 18 if you have it.

## Instructions

Implement in `solution.py`. No context manager here may suppress exceptions: any exception raised inside the `with` block must propagate unchanged.

### `class Timer(clock=time.perf_counter)`
A class-based context manager, meaning it defines `__enter__` and `__exit__` itself.
- `with Timer() as t:` binds `t` to the `Timer` instance.
- `t.elapsed` is `None` before the block finishes. After it, `elapsed` is `clock()` at exit minus `clock()` at entry, and that holds even if the block raised.
- `clock` is a zero-argument callable returning seconds as a `float`. It is called exactly twice per `with`: once on entry, once on exit.
- The same `Timer` can be used again. Entering it resets `elapsed` to `None` and measures afresh.

### `temporary_attr(obj, name, value)`
A **generator-based** context manager built with `@contextlib.contextmanager`.
- Inside the block, `getattr(obj, name) == value`. It yields `None`.
- On exit, normal or by exception, the attribute is restored to its original value. If it did not exist before, it is deleted.
- Nested uses on the same attribute unwind correctly.

### `atomic_write(path, mode="w", encoding="utf-8")`
A context manager that yields an open file object to write to.
- The data is written to a temporary file **in the same directory** as `path`. When the block finishes normally, the temporary file atomically replaces `path`.
- While the block runs, `path` is untouched: it keeps its old content, or does not exist if it did not exist before.
- If the block raises, `path` keeps its old content (or stays nonexistent), the temporary file is removed, and the exception propagates.
- In every case, no extra files are left in the directory afterwards.
- `mode` is `"w"` (text, using `encoding`) or `"wb"` (binary, `encoding` ignored). Any other mode raises `ValueError` before any file is created.
- `path` may be a `str` or a `pathlib.Path`.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/05-context-managers
```
