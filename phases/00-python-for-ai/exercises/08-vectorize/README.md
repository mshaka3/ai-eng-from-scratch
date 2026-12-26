# 08 · Vectorize it

Comparing every vector against every other vector is the core of embedding search, k-NN, clustering and attention. Doing it with Python loops is hopelessly slow, and doing it with careless broadcasting runs out of memory.

## Concept

- **Vectorization** means expressing a computation as whole-array operations so NumPy runs the loops in C.
- The squared Euclidean distance between `x` and `y` is `||x - y||² = Σ (x_k - y_k)²`. It expands algebraically into terms that are cheap to compute for *all pairs at once*. Work out that expansion yourself.
- **Cosine similarity** is `x·y / (||x|| ||y||)`: the cosine of the angle between two vectors, in `[-1, 1]`, ignoring their lengths. It is the standard similarity for text embeddings.
- **k-nearest neighbours** returns the indices of the `k` closest points. `np.argsort` sorts indices by value; `np.argpartition` finds the smallest `k` without fully sorting.
- Floating point arithmetic is not exact. Algebraically equal formulas can give different results, for example a tiny negative number where the true answer is `0`.

Read: [*From Python to NumPy*](https://www.labri.fr/perso/nrougier/from-python-to-numpy/), ch. 3 ("Code vectorization"); *Python Data Science Handbook*, "Sorting Arrays" (it builds k-NN step by step, but avoid its memory-hungry distance trick, for the reason below).

## Instructions

Implement in `solution.py`. No function may use Python loops, comprehensions, `map`, or `np.vectorize` and friends. Inputs are `float64` arrays and must not be modified.

### `pairwise_sq_distances(X, Y) -> ndarray`
`X` is `(n, d)` and `Y` is `(m, d)`. Return `(n, m)` with `D[i, j] = ||X[i] - Y[j]||²`.
- Every entry is `>= 0`, even where floating point error would make it slightly negative.
- **Memory:** must never allocate an `(n, m, d)` intermediate. For `n = m = 400, d = 512`, peak extra memory must stay under 40 MB. A full `(n, m, d)` array would be about 650 MB.
- Mismatched `d` raises `ValueError`.

### `cosine_similarity_matrix(X, Y) -> ndarray`
`X` is `(n, d)` and `Y` is `(m, d)`. Return `(n, m)` with `S[i, j] = cos(X[i], Y[j])`.
- Every entry lies in `[-1, 1]`, even where floating point error would push it just past.
- If either vector is all zeros, the similarity is `0`. No `nan`, and no NumPy warnings.
- Same memory rule as above.

### `knn(query, X, k) -> ndarray`
`query` is `(d,)` and `X` is `(n, d)`. Return an integer array of shape `(k,)` with the indices of the `k` rows of `X` closest to `query` by Euclidean distance, **nearest first**.
- Rows at exactly equal distance are ordered by smaller index first.
- `k < 1` or `k > n` raises `ValueError`.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/08-vectorize
```
