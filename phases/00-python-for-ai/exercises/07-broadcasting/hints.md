# Hints: 07 · Shapes and broadcasting

<details><summary>Hint 1 (Part A): the alignment method</summary>

Write the two shapes right-aligned, one above the other, and pad the shorter one on the left with 1s. Go column by column: equal is fine, a 1 stretches to the other size, anything else is an error.

```text
   (8, 1, 6, 1)
   (1, 7, 1, 5)   <- (7, 1, 5) padded
```
</details>

<details><summary>Hint 2 (Part A): <code>@</code> rules</summary>

For 1-D @ 1-D, the result is a dot product (a scalar, whose shape is `()`). For N-D, the last two axes do the matrix multiply `(..., n, k) @ (..., k, m) -> (..., n, m)`, and the leading axes broadcast. The inner `k` must match.
</details>

<details><summary>Hint 3: <code>keepdims</code></summary>

`x.mean(axis=1)` has shape `(n,)`, which broadcasts against `(n, d)` along the *wrong* axis, or fails. `x.mean(axis=1, keepdims=True)` has shape `(n, 1)` and broadcasts across each row.
</details>

<details><summary>Hint 4: <code>outer_sum</code></summary>

Make `a` a column and `b` a row, and let broadcasting do the rest.
</details>

<details><summary>Hint 5: avoiding the eps branch</summary>

`np.maximum(norms, eps)` replaces tiny norms element-wise, with no `if` needed.
</details>

<details><summary>Hint 6: dividing without a warning</summary>

`np.where(std == 0, 0, (x - mean) / std)` still *computes* the division everywhere, including by zero, so it still warns. Either divide by a "safe" std that has the zeros replaced first, or look at the `where=` and `out=` arguments of `np.divide`.
</details>
