# M2 · Similarity: every vector against every vector

Search means comparing a query with every document, and k-NN means comparing every point with every other point. In this Milestone you compute those comparisons for all pairs at once: cosine similarity, the standard score for text embeddings, and squared Euclidean distance. Both must be fast and must not run out of memory.

## Concept

### Refresher: dot product, norm, cosine

For two vectors `x` and `y` of length `d`:

- **dot product:** `x · y = Σ x_k y_k`. In NumPy, `x @ y`.
- **L2 norm** (length): `||x|| = sqrt(x · x)`. In NumPy, `np.linalg.norm(x)`.
- **cosine similarity:** `x · y / (||x|| ||y||)`, the cosine of the angle between them. `1` means same direction, `0` means unrelated (perpendicular), `-1` means opposite. Length is ignored, so a long document and a short one about the same topic score high.
- If both vectors already have norm 1, cosine similarity is just their dot product.

```python
import numpy as np
x = np.array([3.0, 4.0])
y = np.array([6.0, 8.0])     # same direction, twice as long
x @ y / (np.linalg.norm(x) * np.linalg.norm(y))   # 1.0
```

### A matrix product is many dot products

`(A @ B)[i, j]` is the dot product of row `i` of `A` with column `j` of `B`. So for a stack of `n` vectors `X` of shape `(n, d)` and `m` vectors `Y` of shape `(m, d)`, `Y.T` has shape `(d, m)`, and `X @ Y.T` has shape `(n, m)`. It holds **every** dot product `X[i] · Y[j]` in one call, computed by highly optimized C (BLAS).

```python
users = np.array([[1.0, 0.0], [0.5, 0.5], [0.0, 1.0]])   # (3, 2): taste for action vs romance
movies = np.array([[0.9, 0.1], [0.2, 0.8]])               # (2, 2): how much of each
users @ movies.T     # (3, 2): how well every user matches every movie
```

### The memory trap

Broadcasting gives another way to compare all pairs: `X[:, None, :] - Y[None, :, :]` has shape `(n, m, d)` and holds every difference vector. It is correct and it is a trap. For `n = m = 10 000` embeddings with `d = 768`, that's 76.8 billion floats, about 600 GB. The `(n, m)` result alone is only 800 MB. The functions below must never build the `(n, m, d)` array.

The squared Euclidean distance `||x - y||²` can be rewritten so that every pair is computed without forming any differences. Expand `(x - y) · (x - y)` and work it out yourself. That's part of this Milestone.

### Floating point is not exact

```python
0.1 + 0.2 == 0.3          # False: 0.30000000000000004
```

Two formulas that are equal on paper can give slightly different results. A computed cosine can come out as `1.0000000000000002`, and a computed squared distance as `-1e-12`, where the true values are `1` and `0`. Downstream code may take a square root, or `arccos`, of these. So clamp results to the range they must lie in.

## Learn

- 3Blue1Brown, [Dot products and duality](https://www.3blue1brown.com/lessons/dot-products) (video), if the dot product needs a refresher.
- Nicolas Rougier, [*From Python to NumPy*](https://www.labri.fr/perso/nrougier/from-python-to-numpy/), ch. 3 ("Code vectorization").
- *Python Data Science Handbook*: [Computation on Arrays: Broadcasting](https://jakevdp.github.io/PythonDataScienceHandbook/02.05-computation-on-arrays-broadcasting.html), again if M1 felt shaky.

## Reference

[`numpy.matmul`](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html), [`numpy.linalg.norm`](https://numpy.org/doc/stable/reference/generated/numpy.linalg.norm.html).

## Instructions

Implement in `vector_search/similarity.py`. You may use your M1 functions.

### `cosine_similarity(X, Y) -> ndarray`
`X` is `(n, d)` and `Y` is `(m, d)`. Return `(n, m)` with `S[i, j] = cos(X[i], Y[j])`.
- Every entry lies in `[-1, 1]`, even where floating point error would push it just past.
- If either vector is all zeros, the similarity is `0`. No `nan`, and no NumPy warnings.
- Mismatched `d` raises `ValueError`.

### `pairwise_sq_distances(X, Y) -> ndarray`
`X` is `(n, d)` and `Y` is `(m, d)`. Return `(n, m)` with `D[i, j] = ||X[i] - Y[j]||²`.
- Every entry is `>= 0`, even where floating point error would make it slightly negative.
- Mismatched `d` raises `ValueError`.

Constraints, for both functions:
- **Memory:** never allocate an `(n, m, d)` intermediate. For `n = m = 400, d = 512`, peak extra memory must stay under 40 MB. A full `(n, m, d)` array would be about 650 MB.
- No Python loops, comprehensions, `map`, or `np.vectorize` and friends.
- Inputs are `float64` arrays and must not be modified.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/03-vector-search/tests/test_m2_similarity.py
```

When it's green, ask for a Review.
