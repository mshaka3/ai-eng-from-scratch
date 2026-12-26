# 07 · Shapes and broadcasting

Most bugs in ML code are shape bugs. You need to predict the shape of an array expression in your head before you run it.

## Concept

- An `ndarray` has a `shape` (a tuple, one entry per axis) and a `dtype`. Operations between arrays are **element-wise** and run in C, which is far faster than Python loops.
- **Broadcasting** lets arrays of different shapes combine. Align the shapes from the right. Two dimensions are compatible if they are equal or one of them is `1`, and a missing dimension counts as `1`. Each size-1 dimension is stretched to match. If any pair is incompatible, NumPy raises `ValueError`.
- **Reductions** (`sum`, `mean`, `max`, ...) with `axis=k` remove axis `k`. With `keepdims=True` they keep it as size `1`, which is often exactly what you need to broadcast the result back.
- `x[:, None]` (or `np.newaxis`) inserts a size-1 axis. `@` is matrix multiplication; for arrays with more than 2 dimensions, the leading axes are batch axes that broadcast.

Read: NumPy user guide, [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html) and [Indexing on ndarrays](https://numpy.org/doc/stable/user/basics.indexing.html); [*From Python to NumPy*](https://www.labri.fr/perso/nrougier/from-python-to-numpy/), ch. 2–3; *Python Data Science Handbook*, "Computation on Arrays: Broadcasting".

## Instructions

### Part A: predict, then assert

In `solution.py`, set each constant `Q1` … `Q16` to the **shape** (a tuple of ints) the expression produces, or to `None` if it raises an error. `a`, `b` etc. stand for arrays of the given shapes, e.g. `np.ones((3, 1))`.

**Work these out on paper first. Only check with NumPy afterwards, and if your prediction was wrong, figure out why.**

| | Expression |
|---|---|
| Q1 | `(3, 1) + (4,)` |
| Q2 | `(5, 4) + (4,)` |
| Q3 | `(5, 4) + (5,)` |
| Q4 | `(2, 1, 3) * (4, 1)` |
| Q5 | `(8, 1, 6, 1) + (7, 1, 5)` |
| Q6 | `(3,) + (3, 1)` |
| Q7 | `(3,) @ (3,)` |
| Q8 | `(2, 3, 4) @ (4, 5)` |
| Q9 | `(4, 3) @ (4, 3)` |
| Q10 | `(32, 10, 64) @ (32, 64, 10)` |
| Q11 | `x.sum(axis=0)` where `x` is `(2, 3, 4)` |
| Q12 | `x.mean(axis=-1, keepdims=True)` where `x` is `(2, 3, 4)` |
| Q13 | `x[:, None, :]` where `x` is `(3, 4)` |
| Q14 | `x[None] + y` where `x` is `(3, 4)` and `y` is `(5, 1, 4)` |
| Q15 | `x.transpose(2, 0, 1)` where `x` is `(2, 3, 4)` |
| Q16 | `x.reshape(2, -1)` where `x` is `(6,)` |

### Part B: implement with broadcasting

None of these functions may use Python loops, comprehensions, `map`, or `np.vectorize` / `np.apply_along_axis`. None may modify its inputs. All take and return float `ndarray`s.

- **`center_columns(x)`**: `x` is `(n, d)`. Subtract each column's mean, so every column of the result has mean 0.
- **`normalize_rows(x, eps=1e-12)`**: `x` is `(n, d)`. Divide each row by its L2 norm, so every row has norm 1. A row whose norm is below `eps` is divided by `eps` instead, so all-zero rows stay all-zero and never become `nan`.
- **`outer_sum(a, b)`**: `a` is `(n,)` and `b` is `(m,)`. Return `(n, m)` with `out[i, j] == a[i] + b[j]`.
- **`standardize(x, axis=0)`**: z-score along `axis`: `(x - mean) / std`, using the population std (`ddof=0`), for an array with any number of dimensions. Where the std is `0`, the result is `0`. Must not emit any NumPy warning (such as divide-by-zero).

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/07-broadcasting
```
