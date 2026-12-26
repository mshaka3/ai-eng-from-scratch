# Hints: 09 · Indexing and masking

<details><summary>Hint 1: descending order with stable ties</summary>

Reversing an ascending stable sort breaks tie order (equal values come out highest-index first). Sort the *negated* values with `kind="stable"` instead.
</details>

<details><summary>Hint 2: picking values by per-row indices</summary>

`np.take_along_axis(x, idx, axis=1)` picks `x[i, idx[i, j]]` for every `i, j`.
</details>

<details><summary>Hint 3: building the padding mask</summary>

Compare a row vector of positions `np.arange(max_len)` against a column of lengths `lengths[:, None]`. Broadcasting produces the whole `(b, max_len)` mask in one comparison.
</details>

<details><summary>Hint 4: masked mean</summary>

Turn the mask into floats with an extra axis, `(b, t, 1)`. Multiply, sum over `t`, and divide by the count of `True`s per row. Use `np.maximum(count, 1)` so empty rows don't divide by zero: their sum is 0 anyway.
</details>

<details><summary>Hint 5: catching negative ids</summary>

Check `(ids < 0).any() or (ids >= V).any()` yourself before indexing. For an empty `ids`, `.any()` is `False`.
</details>

<details><summary>Hint 6: accumulating duplicates</summary>

`np.add.at(out, ids, values)` performs an *unbuffered* add, so repeated indices each contribute. Make `out` a float array of zeros with the right shape: `(n,) + values.shape[1:]`.
</details>
