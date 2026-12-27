# Hints: P2 · M1 · Decorators

Open one hint at a time.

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

<details><summary>Hint 3: where the counter lives, and keeping pyright happy</summary>

Store the counter as an attribute on the function you return. The wrapper can refer to that function by name inside its body, because the name is looked up when the wrapper *runs*, not when it is defined.

To type it, `cast` once after defining the wrapper and use the cast name everywhere:

```text
counted = cast(Counted, wrapper)
counted.calls = 0
```
</details>

<details><summary>Hint 4: a hashable cache key</summary>

`args` is already a tuple. `kwargs` is a dict, which is unhashable and remembers insertion order. `frozenset(kwargs.items())` or `tuple(sorted(kwargs.items()))` makes it hashable and order-independent. Combine both parts into one tuple.

Building that key raises `TypeError` by itself when an argument is unhashable, which is exactly the behaviour you want.
</details>

<details><summary>Hint 5: caching <code>None</code></summary>

`if cache.get(key):` treats a cached `None` or `0` as a miss. Test membership with `key in cache` instead.
</details>

<details><summary>Hint 6: <code>cache_clear</code></summary>

Define a small inner function that clears the dict and resets the counters, then attach it as an attribute, the same way as `hits` and `misses`.
</details>
