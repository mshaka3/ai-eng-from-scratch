# M4 · Masks, padding and pooling

Neural embedding models don't count words. They look up a learned vector for every token, then **pool** those vectors into one vector per sentence. Sentences in a batch have different lengths, so they are padded to a common length, and a mask records which positions are real. In this Milestone you build that pipeline: padding masks, embedding lookup, masked mean pooling, and its mirror image, scatter-add. Each one has a classic bug.

## Concept

### Boolean masks

```python
import numpy as np
temps = np.array([12.0, -3.0, 25.0, 0.0])
cold = temps < 5          # array([False,  True, False,  True]): a comparison gives a mask
temps[cold]               # array([-3., 0.]): select where True (the result is 1-D)
cold.sum()                # 2: True counts as 1
np.where(cold, 0.0, temps)   # array([12., 0., 25., 0.]): pick per element, like a vectorized ternary
```

Comparisons broadcast like any other operation, so one comparison can build a whole 2-D mask:

```python
np.arange(4)[None, :] >= np.array([1, 3])[:, None]
# array([[False,  True,  True,  True],
#        [False, False, False,  True]])
```

### Padding

Three sentences of length 2, 0 and 3, padded to length 3:

```text
token_ids              mask
[[ 7,  4, -1],         [[ True,  True, False],
 [-1, -1, -1],          [False, False, False],
 [ 2,  9,  5]]          [ True,  True,  True]]
```

The values at padded positions are junk (`-1` here, often `0`). Any computation over the sequence (an average, attention) must ignore them, and an empty sequence must not produce `nan`.

### Fancy indexing: lookup by id

```python
colors = np.array([[255, 0, 0], [0, 255, 0], [0, 0, 255]])   # (3, 3): a lookup table
ids = np.array([[2, 0], [1, 1]])                              # (2, 2)
colors[ids].shape        # (2, 2, 3): ids.shape + one row of the table
```

Indexing a table with an integer array returns `ids.shape + table.shape[1:]`. That's exactly how an embedding layer works: a `(vocab_size, d)` table indexed by `(batch, seq_len)` token ids gives `(batch, seq_len, d)`.

Beware: **negative ids wrap around**, as with Python lists. `colors[-1]` is the last row, not an error. For token ids, a `-1` almost always means a bug or padding, so silently returning the last row is wrong.

### Gather and scatter

*Gather* reads rows: `table[ids]`. *Scatter* is the reverse: it writes values into rows `out[ids]`. Scatter-add is how the gradient of an embedding lookup flows back to the table, and how you count or sum things by group. Watch what happens with duplicate ids:

```python
hits = np.zeros(3)
hits[np.array([0, 0, 2])] += 1
hits        # array([1., 0., 1.]): not [2, 0, 1]!
```

`hits[ids] += 1` reads `hits[ids]` once, adds 1 to each copy, then writes back, so the second write to index 0 overwrites the first. NumPy has an unbuffered version for exactly this case. Find it in the Reference below.

## Learn

- *Python Data Science Handbook*:
  - [Comparisons, Masks, and Boolean Logic](https://jakevdp.github.io/PythonDataScienceHandbook/02.06-boolean-arrays-and-masks.html)
  - [Fancy Indexing](https://jakevdp.github.io/PythonDataScienceHandbook/02.07-fancy-indexing.html), all of it this time. "Modifying Values with Fancy Indexing" covers the duplicate-index trap.

## Reference

NumPy user guide, [Indexing on ndarrays](https://numpy.org/doc/stable/user/basics.indexing.html) (especially "Advanced indexing"); [`numpy.ufunc.at`](https://numpy.org/doc/stable/reference/generated/numpy.ufunc.at.html).

## Instructions

Implement in `vector_search/pooling.py`.

### `padding_mask(lengths, max_len=None) -> ndarray`
`lengths` is a 1-D integer array of shape `(b,)`. Return a boolean array of shape `(b, max_len)` where `mask[i, j]` is `True` iff `j < lengths[i]`.
- `max_len` defaults to `max(lengths)`, or to `0` if `lengths` is empty.
- A negative length, or a length greater than `max_len`, raises `ValueError`.

### `masked_mean(x, mask) -> ndarray`
`x` is `(b, t, d)` and `mask` is a boolean array of shape `(b, t)`. Return `(b, d)`: for each batch row, the mean of `x[i, j]` over the positions `j` where `mask[i, j]` is `True`.
- A batch row with no `True` positions gives all zeros, with no NumPy warnings.

### `gather_rows(table, ids) -> ndarray`
`table` is `(V, d)` and `ids` is an integer array of **any** shape. Return `table[ids]`, of shape `ids.shape + (d,)`.
- Any id `< 0` or `>= V` raises `IndexError`.

### `scatter_add(n, ids, values) -> ndarray`
`ids` is a 1-D integer array of shape `(k,)`, and `values` has shape `(k,)` or `(k, d)`. Return a `float64` array of shape `(n,)` or `(n, d)`, starting from zeros, where every `values[i]` is **added** into row `ids[i]`.
- Duplicate ids accumulate: `scatter_add(3, [1, 1], [2.0, 5.0])` is `[0, 7, 0]`.
- Any id `< 0` or `>= n` raises `IndexError`.

### `sentence_embeddings(table, token_ids, lengths) -> ndarray`
The whole pipeline. `table` is a `(V, d)` embedding table, `token_ids` is a padded `(b, t)` integer array, and `lengths` is `(b,)`. Return `(b, d)`: for each sentence, the mean of the table rows of its real tokens.
- Position `j` of sentence `i` is real iff `j < lengths[i]`. Padding positions may hold **any** integer, including negative or out-of-range ones, and must be ignored.
- A real token id `< 0` or `>= V` raises `IndexError`.
- A length `< 0` or `> t` raises `ValueError`.
- An empty sentence gives all zeros, with no NumPy warnings.

Constraints:
- No function may use Python loops, comprehensions, `map`, or `np.vectorize` and friends.
- No function may modify its inputs.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/03-vector-search/tests/test_m4_masking.py
```

When it's green, ask for a Review. That's the last Milestone of this Project.
