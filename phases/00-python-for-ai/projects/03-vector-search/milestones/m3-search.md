# M3 · Search: top-k, a vector index, k-NN

With similarity scores in hand, search is "sort and take the best k". In this Milestone you write `top_k`, wrap everything in a `VectorIndex` you can add documents to and query, and reuse the same machinery for k-nearest-neighbour classification. The last test runs your whole pipeline: text → TF-IDF → index → search.

## Concept

### Sorting by index

```python
import numpy as np
prices = np.array([30.0, 10.0, 20.0])
np.sort(prices)        # array([10., 20., 30.]): the values, sorted
np.argsort(prices)     # array([1, 2, 0]): the *indices* that would sort it
prices[np.argsort(prices)]   # array([10., 20., 30.])
```

For search you want the indices: they tell you *which* documents won. `np.argsort` sorts ascending. With `axis=1`, it sorts each row of a 2-D array independently.

A sort is **stable** if equal values keep their original order. Ties are common in search (two documents with the same score), and results must not shuffle between runs or machines. Check what `np.argsort` promises by default, and what its `kind` argument does.

### Picking values with per-row indices

```python
grades = np.array([[70.0, 95.0, 80.0],
                   [60.0, 50.0, 90.0]])
best = np.argmax(grades, axis=1)          # array([1, 2]): column of each row's max
order = np.argsort(grades, axis=1)        # (2, 3): column indices, per row
np.take_along_axis(grades, order, axis=1) # each row sorted: [[70, 80, 95], [50, 60, 90]]
```

`np.take_along_axis(a, idx, axis=1)` returns `a[i, idx[i, j]]` for every `i, j`. Plain `grades[order]` would do something else entirely: try it.

`np.argmax` returns the **first** index of the maximum when there are ties. `np.bincount([2, 0, 2])` counts how often each non-negative integer occurs: `array([1, 0, 2])`.

### k-nearest-neighbour classification

To classify a new point, find the `k` training points closest to it and take a majority vote of their labels. There is no training step: the "model" is the data. k-NN is the simplest classifier there is, and it's still a strong baseline on top of embeddings.

### Views and copies

```python
a = np.array([1.0, 2.0, 3.0])
b = a              # the same array under another name, like TS object references
c = a[0:2]         # a *view*: a window onto a's memory
d = a.copy()       # an independent copy
a[0] = 99.0
b[0], c[0], d[0]   # (99.0, 99.0, 1.0)
```

Slices are views. `np.vstack`, `np.concatenate`, arithmetic and fancy indexing return new arrays. A class that stores an array it was given must decide whether a later change to the caller's array is allowed to change its state. For an index, it isn't.

### `np.float64` is not `float`

```python
s = np.array([0.5])[0]
type(s)                    # <class 'numpy.float64'>
isinstance(s, float)       # True: np.float64 subclasses float...
type(float(s)) is float    # ...but only float(s) is a plain Python float
```

A function that returns results to callers (or to JSON) should return plain Python types.

## Learn

- *Python Data Science Handbook*: [Sorting Arrays](https://jakevdp.github.io/PythonDataScienceHandbook/02.08-sorting.html). It builds k-NN step by step, but avoid its memory-hungry distance trick: you already have a better one from M2.
- *Python Data Science Handbook*: [Fancy Indexing](https://jakevdp.github.io/PythonDataScienceHandbook/02.07-fancy-indexing.html), up to "Modifying Values with Fancy Indexing".

## Reference

[`numpy.argsort`](https://numpy.org/doc/stable/reference/generated/numpy.argsort.html), [`numpy.take_along_axis`](https://numpy.org/doc/stable/reference/generated/numpy.take_along_axis.html), [`numpy.argmax`](https://numpy.org/doc/stable/reference/generated/numpy.argmax.html).

## Instructions

Implement in `vector_search/search.py`. You may use your M1 and M2 functions.

### `top_k(scores, k) -> tuple[ndarray, ndarray]`
`scores` is `(n, m)`. Return `(values, indices)`, both `(n, k)`. Row `i` holds the `k` largest entries of `scores[i]` **in descending order**, along with their column indices.
- Equal values are ordered by smaller column index first.
- `k < 1` or `k > m` raises `ValueError`.

### `knn_classify(train_X, train_y, queries, k) -> ndarray`
`train_X` is `(n, d)`, `train_y` is `(n,)` non-negative integer labels, `queries` is `(q, d)`. Return an integer array of shape `(q,)` with the predicted label of each query:
- Take the `k` training rows closest to the query by Euclidean distance. At equal distance, the smaller index comes first.
- Predict the most common label among them. A tie in the vote goes to the smallest label.
- `k < 1` or `k > n` raises `ValueError`, and so does `len(train_y) != n`.

### `VectorIndex`
An index of named vectors searched by cosine similarity.
- **`VectorIndex(dim)`** creates an empty index for vectors of length `dim`. `len(index)` is the number of vectors in it.
- **`add(ids, vectors)`** adds `vectors`, of shape `(len(ids), dim)`, under the string `ids`.
  - Raises `ValueError` if the shape is wrong (including a 1-D array), or if an id is repeated, either within `ids` or with an id already in the index. After an error, the index is unchanged.
  - The index keeps its own data: changing the caller's array afterwards does not change search results.
- **`search(query, k) -> list[tuple[str, float]]`** returns up to `k` `(id, score)` pairs, best first, where the score is the cosine similarity between `query` and the stored vector, as a plain `float`.
  - Equal scores come in the order the vectors were added.
  - With fewer than `k` vectors, it returns them all. An empty index returns `[]`.
  - A zero vector (stored or query) has similarity `0` to everything.
  - `k < 1` raises `ValueError`, and so does a query whose shape is not `(dim,)`.

Constraints:
- `top_k` and `knn_classify` must not use Python loops, comprehensions, `map`, or `np.vectorize` and friends. `VectorIndex` is glue code: loops are fine there, but its search should be built on the vectorized functions.
- No function or method may modify its inputs.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/03-vector-search/tests/test_m3_search.py
```

When it's green, ask for a Review.
