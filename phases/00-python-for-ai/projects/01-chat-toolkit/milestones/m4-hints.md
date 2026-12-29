# Hints · M4 Context managers

Open one hint at a time.

<details><summary>Hint 1: Timer's <code>__exit__</code></summary>

Its signature is `__exit__(self, exc_type, exc, tb)`. Record the elapsed time and let the method return nothing: an implicit `None` means "don't suppress". Store the entry time on `self` in `__enter__`, so `__exit__` can read it.
</details>

<details><summary>Hint 2: the return type of a generator-based context manager</summary>

The starter's `AbstractContextManager[IO[Any]]` describes what callers get. Once you add `@contextmanager`, annotate the generator function itself as returning `Iterator[IO[Any]]` (from `collections.abc`), since it is a generator that yields one file.
</details>

<details><summary>Hint 3: a temp file in the same directory</summary>

`tempfile.mkstemp(dir=...)` creates a file in a directory you choose and returns `(fd, path)`, where `fd` is a low-level file descriptor. `os.fdopen(fd, mode, encoding=...)` turns it into a normal file object. `tempfile.NamedTemporaryFile(dir=..., delete=False)` also works.
</details>

<details><summary>Hint 4: order of operations in <code>atomic_write</code></summary>

Validate the mode, then create the temp file, then `try: yield f`. On an exception: close the file, delete the temp file, then re-raise. After a normal exit: close the file, then `os.replace(tmp, path)`. Put those two lines inside the `try` too, right after the `yield`: if the replace fails, the same `except` then removes the temp file.
</details>

<details><summary>Hint 5: one line per message</summary>

`json.dumps(obj)` turns a dict into a one-line string, because it escapes newlines inside strings as `\n`. Pass `ensure_ascii=False` to keep non-ASCII characters readable in the file.
</details>

<details><summary>Hint 6: loading</summary>

Your M3 `read_jsonl` already reads the file lazily, skips blank lines and reports line numbers. Your M1 `Conversation.from_api` already applies every rule. `load_conversation` can be one line.
</details>
