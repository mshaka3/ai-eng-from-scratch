# Hints: M4 · Masks, padding and pooling

Open one hint at a time.

<details><summary>Hint 1: building the padding mask</summary>

Compare a row vector of positions `np.arange(max_len)` against a column of lengths `lengths[:, None]`. Broadcasting produces the whole `(b, max_len)` mask in one comparison.
</details>

<details><summary>Hint 2: masked mean</summary>

Turn the mask into floats with an extra axis, `(b, t, 1)`. Multiply, sum over `t`, and divide by the count of `True`s per row. Use `np.maximum(count, 1)` so empty rows don't divide by zero: their sum is 0 anyway.
</details>

<details><summary>Hint 3: catching bad ids</summary>

Check `(ids < 0).any() or (ids >= V).any()` yourself before indexing, and `raise IndexError(...)`. For an empty `ids`, `.any()` is `False`.
</details>

<details><summary>Hint 4: accumulating duplicates</summary>

`np.add.at(out, ids, values)` performs an *unbuffered* add, so repeated indices each contribute. Make `out` a float array of zeros with the right shape: `(n,) + values.shape[1:]`.
</details>

<details><summary>Hint 5: junk ids in the padding</summary>

`gather_rows` rejects the junk ids at padded positions. Before the lookup, replace every padded id with one that is always valid (`0`), using the mask and `np.where`. The mask then removes those rows from the mean anyway.
</details>
