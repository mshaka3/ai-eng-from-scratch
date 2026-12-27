# Hints · M3 Generators

Open one hint at a time.

<details><summary>Hint 1: "raises at call time" vs. a generator function</summary>

If a function contains `yield`, none of its body runs until the first `next()`, including your `raise ValueError`. To validate eagerly, split it in two: a plain function that validates, then returns a call to an inner generator function.
</details>

<details><summary>Hint 2: taking n items lazily</summary>

Turn the input into an iterator once with `iter(...)`. Then `list(itertools.islice(it, n))` takes up to `n` items from where you left off, and it gives an empty list when the source is exhausted.
</details>

<details><summary>Hint 3: line numbers</summary>

`enumerate(f, start=1)` over an open file yields `(line_number, line)` pairs.
</details>

<details><summary>Hint 4: keeping the file open lazily and closing it</summary>

A `with open(path) as f:` block *inside* the generator function, wrapping the loop, opens on first `next()` and closes when the loop finishes.
</details>

<details><summary>Hint 5: invalid JSON</summary>

`json.loads` raises `json.JSONDecodeError` (a subclass of `ValueError`). Catch it and raise your own `ValueError` with the line number, using `raise ... from err`.
</details>

<details><summary>Hint 6: when to stop chunking</summary>

After yielding the window that starts at `start`, you are done if `start + size >= len(text)`.
</details>
