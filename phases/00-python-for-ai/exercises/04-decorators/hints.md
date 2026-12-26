# Hints: 04 · Decorators

<details><summary>Hint 1: the shape of a decorator</summary>

```text
def deco(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        ...  # before
        result = func(*args, **kwargs)
        ...  # after
        return result
    return wrapper
```
</details>

<details><summary>Hint 2: counting even when the call raises</summary>

Increment *before* calling `func`, or use `try/finally`.
</details>

<details><summary>Hint 3: a decorator with arguments has three layers</summary>

`retry(...)` validates its arguments and returns `decorator`. `decorator(func)` returns `wrapper`. `wrapper(*args, **kwargs)` does the work. Validation must happen in the outer layer.
</details>

<details><summary>Hint 4: re-raising the same exception</summary>

A bare `raise` inside an `except` block re-raises the exception being handled. `isinstance(err, exceptions)` accepts both a single class and a tuple of classes.
</details>

<details><summary>Hint 5: a hashable cache key</summary>

`args` is already a tuple. `kwargs` is a dict (unhashable, ordered). `frozenset(kwargs.items())` or `tuple(sorted(kwargs.items()))` makes it hashable and order-independent.
</details>

<details><summary>Hint 6: caching <code>None</code></summary>

`if cache.get(key):` treats a cached `None` or `0` as a miss. Test membership with `key in cache` instead.
</details>
