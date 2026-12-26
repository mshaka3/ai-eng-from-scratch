# Hints: 02 · Protocols

<details><summary>Hint 1: declaring Protocol methods</summary>

In a Protocol, a method body can just be `...`. The signature is what matters.
</details>

<details><summary>Hint 2: fast lookups</summary>

Build a `dict` from token to id once in `__init__` and keep it, plus the reverse mapping for `decode`. Comparing the length of a set against the length of the vocab detects duplicates.
</details>

<details><summary>Hint 3: read-only property</summary>

A `@property` without a setter raises `AttributeError` when assigned to. Keep the real data in an attribute with a leading underscore.
</details>

<details><summary>Hint 4: <code>from_corpus</code> and <code>__init__</code></summary>

Nothing stops `WordTokenizer` from having its own `__init__` (for example taking the sorted word list). `from_corpus` computes that list and then calls `cls(...)`.
</details>

<details><summary>Hint 5: negative ids</summary>

`my_list[-1]` is valid Python and returns the last item, so indexing a list with a user-supplied id quietly accepts negatives. Check the range yourself.
</details>

<details><summary>Hint 6: <code>longest</code> with a one-shot iterable</summary>

The built-in `max` accepts a `key=` function and a `default=` value, and returns the *first* maximal item.
</details>
