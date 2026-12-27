# Hints: P2 · M2 · Retry with backoff

Open one hint at a time.

<details><summary>Hint 1: three layers</summary>

`retry(...)` validates its arguments and returns `decorator`. `decorator(func)` returns `wrapper`. `wrapper(*args, **kwargs)` does the work. Validation goes in the outer layer, so it runs when `retry(...)` is called.
</details>

<details><summary>Hint 2: the loop</summary>

Loop over the attempt numbers `0 .. times-1`. On success, `return` immediately. The attempt number is also the `k` in the delay formula.
</details>

<details><summary>Hint 3: catching only the right exceptions</summary>

`except exceptions:` works whether `exceptions` is one class or a tuple of classes. Anything else isn't caught, so it propagates on its own.
</details>

<details><summary>Hint 4: the last attempt</summary>

Inside the `except` block, check whether this was the last attempt *before* sleeping. If it was, a bare `raise` re-raises the very same exception object.
</details>
