# Hints: M1 · Arrays, shapes and broadcasting

Open one hint at a time.

<details><summary>Hint 1 (Part A): the alignment method</summary>

Write the two shapes right-aligned, one above the other, and pad the shorter one on the left with 1s. Go column by column: equal is fine, a 1 stretches to the other size, anything else is an error.

```text
   (8, 1, 6, 1)
   (1, 7, 1, 5)   <- (7, 1, 5) padded
```
</details>

<details><summary>Hint 2 (Part A): <code>@</code> rules</summary>

For 1-D @ 1-D, the result is a dot product: a scalar, whose shape is `()`. For N-D, the last two axes do the matrix multiply `(..., n, k) @ (..., k, m) -> (..., n, m)`, and the leading axes broadcast. The inner `k` must match.
</details>

<details><summary>Hint 3: <code>build_vocab</code></summary>

A `set` collects distinct tokens. `sorted(...)` turns it into an alphabetical list, and `enumerate` gives you the ids. A dict comprehension builds the result in one line.
</details>

<details><summary>Hint 4: <code>keepdims</code></summary>

`x.sum(axis=1)` has shape `(n,)`, which broadcasts against `(n, d)` along the *wrong* axis, or fails. `x.sum(axis=1, keepdims=True)` has shape `(n, 1)` and broadcasts across each row.
</details>

<details><summary>Hint 5: avoiding the divide-by-zero branch</summary>

`np.maximum(norms, eps)` replaces tiny values element-wise, with no `if` needed. For `tf`, think about what you can divide an all-zero row by so the result is still all zeros: any positive number works.
</details>

<details><summary>Hint 6: document frequency</summary>

`counts > 0` is a boolean array. Summing booleans counts the `True`s. Which axis do you collapse to get one number per word?
</details>
