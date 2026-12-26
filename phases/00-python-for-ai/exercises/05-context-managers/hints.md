# Hints: 05 · Context managers

<details><summary>Hint 1: Timer's <code>__exit__</code></summary>

Its signature is `__exit__(self, exc_type, exc, tb)`. Record the elapsed time and let the method return nothing: an implicit `None` means "don't suppress".
</details>

<details><summary>Hint 2: cleanup that survives exceptions in a generator-based manager</summary>

Wrap the `yield` in `try: ... finally:`. Without the `finally`, an exception from the block is raised at the `yield` and your cleanup code never runs.
</details>

<details><summary>Hint 3: "did the attribute exist?"</summary>

`hasattr(obj, name)` before you change it tells you whether to restore with `setattr` or remove with `delattr`. A unique sentinel object (`_MISSING = object()`) used with `getattr(obj, name, _MISSING)` works too.
</details>

<details><summary>Hint 4: a temp file in the same directory</summary>

`tempfile.NamedTemporaryFile(dir=..., delete=False)` or `tempfile.mkstemp(dir=...)` both create a file in a directory you choose. `Path(path).parent` is the directory.
</details>

<details><summary>Hint 5: order of operations in <code>atomic_write</code></summary>

Validate the mode, then create the temp file, then `try: yield f`. After a normal exit: close the file, then `os.replace(tmp, path)`. On an exception: close the file, delete the temp file, then re-raise. `@contextmanager` keeps this short.
</details>
