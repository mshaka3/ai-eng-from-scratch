# 09 · Indexing and masking

Sequences in a batch have different lengths, embeddings are looked up by token id, and gradients flow back to the rows that were used. All of these come down to fancy indexing and boolean masks, and each has a classic bug.

## Concept

- **Boolean masks**: `x[mask]` selects the elements where `mask` is `True`. Comparisons like `x > 0` produce masks, and masks broadcast like any other array.
- **Fancy (integer-array) indexing**: `table[ids]` with an integer array `ids` returns an array of shape `ids.shape + table.shape[1:]`. This is how an embedding lookup works.
- **Padding**: sequences in a batch are padded to a common length. A mask records which positions are real, so padding is excluded from computations such as averages and attention.
- **Scatter vs. gather**: *gather* reads `table[ids]`. *Scatter* writes values into `out[ids]`. When `ids` has duplicates, `out[ids] += v` does **not** accumulate; look at the `np.ufunc.at` methods.
- `np.argsort`, `np.take_along_axis`, `np.arange` and broadcasting comparisons are the main tools here.

Read: NumPy user guide, [Indexing on ndarrays](https://numpy.org/doc/stable/user/basics.indexing.html) (especially "Advanced indexing"); [`numpy.ufunc.at`](https://numpy.org/doc/stable/reference/generated/numpy.ufunc.at.html); [`numpy.take_along_axis`](https://numpy.org/doc/stable/reference/generated/numpy.take_along_axis.html).

## Instructions

Implement in `solution.py`. No function may use Python loops, comprehensions, `map`, or `np.vectorize` and friends, and none may modify its inputs.

### `top_k(x, k) -> tuple[ndarray, ndarray]`
`x` is `(n, m)`. Return `(values, indices)`, both `(n, k)`. Row `i` holds the `k` largest entries of `x[i]` **in descending order**, along with their column indices.
- Equal values are ordered by smaller column index first.
- `k < 1` or `k > m` raises `ValueError`.

### `padding_mask(lengths, max_len=None) -> ndarray`
`lengths` is a 1-D integer array of shape `(b,)`. Return a boolean array of shape `(b, max_len)` where `mask[i, j]` is `True` iff `j < lengths[i]`.
- `max_len` defaults to `max(lengths)`, or to `0` if `lengths` is empty.
- A negative length, or a length greater than `max_len`, raises `ValueError`.

### `masked_mean(x, mask) -> ndarray`
`x` is `(b, t, d)` and `mask` is a boolean array of shape `(b, t)`. Return `(b, d)`: for each batch row, the mean of `x[i, j]` over the positions `j` where `mask[i, j]` is `True`.
- A batch row with no `True` positions gives all zeros, with no NumPy warnings.

### `gather_rows(table, ids) -> ndarray`
`table` is `(V, d)` and `ids` is an integer array of **any** shape. Return `table[ids]`, of shape `ids.shape + (d,)`.
- Any id `< 0` or `>= V` raises `IndexError`. Plain NumPy indexing would silently accept negative ids and wrap them around.

### `scatter_add(n, ids, values) -> ndarray`
`ids` is a 1-D integer array of shape `(k,)`, and `values` has shape `(k,)` or `(k, d)`. Return an array of shape `(n,)` or `(n, d)`, starting from zeros, where every `values[i]` is **added** into row `ids[i]`.
- Duplicate ids accumulate: `scatter_add(3, [1, 1], [2.0, 5.0])` is `[0, 7, 0]`.
- Any id `< 0` or `>= n` raises `IndexError`.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/09-indexing-masking
```
