# M1 · Arrays, shapes and broadcasting

Search starts by turning text into numbers. In this Milestone you turn documents into a matrix with one row per document, weight the words with TF-IDF, and normalize the rows. Along the way you learn the skill most ML code depends on: knowing the shape of every array expression before you run it.

## Concept

Run every example in IPython (`uv run ipython`, then `import numpy as np`; see "Running the examples" in the Phase README).

### Arrays have a shape and a dtype

```python
scores = np.array([[90.0, 60.0, 75.0],
                   [80.0, 70.0, 50.0]])   # 2 students, 3 subjects
scores.shape     # (2, 3): one entry per axis. Axis 0 = rows, axis 1 = columns
scores.ndim      # 2
scores.dtype     # dtype('float64')
scores[1, 2]     # 50.0: row 1, column 2
scores[:, 0]     # array([90., 80.]): every row, column 0 -> shape (2,)
```

A 1-D array of shape `(3,)` is neither a row nor a column. It is just 3 numbers. That difference matters below.

### Operations are element-wise

```python
a = np.array([1.0, 2.0, 3.0])
b = np.array([10.0, 20.0, 30.0])
a + b            # array([11., 22., 33.])
a * b            # array([10., 40., 90.])
a ** 2           # array([1., 4., 9.])
np.sqrt(a)       # also element-wise
```

In TypeScript this would be `a.map((v, i) => v + b[i])`. NumPy runs the loop in C, which is 10–100× faster than a Python loop. That's why ML code avoids Python loops over numbers, and why several functions in this Project must not use them.

### Reductions remove an axis

```python
scores.sum()                  # 425.0: everything
scores.sum(axis=0)            # array([170., 130., 125.]): collapse the rows -> one value per subject
scores.mean(axis=1)           # array([75., 66.67]): collapse the columns -> one value per student
scores.mean(axis=1).shape     # (2,)
scores.mean(axis=1, keepdims=True).shape   # (2, 1): the axis stays, with size 1
```

Read `axis=k` as "the axis that disappears". `keepdims=True` keeps it with size 1, and the example below shows why you'd want that.

### Broadcasting

When two arrays have different shapes, NumPy tries to *broadcast* them:

1. Write the shapes right-aligned. Pad the shorter one on the left with 1s.
2. Compare column by column. Two sizes are compatible if they are equal, or one of them is 1.
3. A size-1 axis is stretched (without copying) to match the other. If any column is incompatible, NumPy raises `ValueError`.

```text
scores        (2, 3)
totals           (3,)   ->  (1, 3)   compatible: the row is reused for every student
result        (2, 3)
```

```python
totals = scores.sum(axis=0)        # (3,) per-subject totals
scores / totals                    # (2, 3): each score as a share of its subject's total
```

Now try it per student:

```python
means = scores.mean(axis=1)        # (2,)
scores - means                     # ValueError: (2, 3) and (2,) -> (1, 2): 3 vs 2 is incompatible
means = scores.mean(axis=1, keepdims=True)   # (2, 1)
scores - means                     # (2, 3): each student's scores minus that student's mean
```

The `(2, 1)` column is stretched across the 3 columns. This is the most common broadcasting pattern in ML code.

### Adding axes, and matrix multiplication

```python
v = np.array([1.0, 2.0, 3.0])      # (3,)
v[:, None].shape                   # (3, 1): a column
v[None, :].shape                   # (1, 3): a row
(v[:, None] * v[None, :]).shape    # (3, 3): every pair multiplied (an outer product)
```

`@` is matrix multiplication. `(n, k) @ (k, m)` gives `(n, m)`, and the inner `k` must match. With more than two dimensions, the last two axes multiply and the leading axes are a batch that broadcasts. `1-D @ 1-D` is a dot product: a single number, of shape `()`.

### Division by zero is a warning, not an error

```python
np.array([1.0, 0.0]) / np.array([0.0, 0.0])   # RuntimeWarning, result array([inf, nan])
```

NumPy doesn't raise here. It warns and fills in `inf` or `nan`, and the `nan` quietly poisons everything computed from it. Several functions below must handle all-zero rows without any warning.

### Bag of words and TF-IDF

A **bag of words** turns a document into a vector of word counts. The vocabulary fixes which word each column stands for. Word order is lost, hence "bag".

Raw counts overrate words like "the", which appear in every document. **TF-IDF** fixes that:

- **TF** (term frequency): a word's count divided by the document's total word count. Long documents don't win just by being long.
- **DF** (document frequency): how many documents contain the word.
- **IDF** (inverse document frequency): large for rare words, small for common ones. This Project uses the smoothed version `ln((1 + n) / (1 + df)) + 1`, where `n` is the number of documents. It's the formula scikit-learn uses by default.

TF-IDF is TF times IDF: a word scores high when it is frequent in this document and rare overall. Before neural embeddings it was the standard way to search text, and it's still used next to them in hybrid search (Phase 7).

## Learn

- NumPy's [absolute beginner's guide](https://numpy.org/doc/stable/user/absolute_beginners.html), up to "Basic array operations", if arrays are new.
- *Python Data Science Handbook*:
  - [The Basics of NumPy Arrays](https://jakevdp.github.io/PythonDataScienceHandbook/02.02-the-basics-of-numpy-arrays.html)
  - [Computation on NumPy Arrays: Universal Functions](https://jakevdp.github.io/PythonDataScienceHandbook/02.03-computation-on-arrays-ufuncs.html)
  - [Aggregations](https://jakevdp.github.io/PythonDataScienceHandbook/02.04-computation-on-arrays-aggregates.html)
  - [Computation on Arrays: Broadcasting](https://jakevdp.github.io/PythonDataScienceHandbook/02.05-computation-on-arrays-broadcasting.html). Its pictures of broadcasting help a lot.
- Nicolas Rougier, [*From Python to NumPy*](https://www.labri.fr/perso/nrougier/from-python-to-numpy/), ch. 2 ("Anatomy of an array").

## Reference

NumPy user guide: [Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html). [`numpy.linalg.norm`](https://numpy.org/doc/stable/reference/generated/numpy.linalg.norm.html), [`numpy.matmul`](https://numpy.org/doc/stable/reference/generated/numpy.matmul.html), [`numpy.divide`](https://numpy.org/doc/stable/reference/generated/numpy.divide.html).

## Instructions

### Part A: predict, then assert (`vector_search/predictions.py`)

Set each constant `Q1` … `Q16` to the **shape** (a tuple of ints) the expression produces, or to `None` if it raises an error. `(3, 1)` stands for an array of that shape, e.g. `np.ones((3, 1))`.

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

### Part B: text to vectors (`vector_search/embed.py`)

`tokenize(text)` is given: it lowercases the text and splits it into runs of letters and digits.

- **`build_vocab(docs) -> dict[str, int]`**: map every distinct token in `docs` to an id. Ids are `0 … V-1`, assigned in alphabetical order of the tokens.
- **`bag_of_words(docs, vocab) -> ndarray`**: return a `float64` array of shape `(len(docs), len(vocab))`, where `out[i, j]` is how many times the token with id `j` occurs in `docs[i]`. Tokens not in `vocab` are ignored.
- **`tfidf(counts) -> ndarray`**: `counts` is an `(n, V)` array of non-negative counts. Return an array of the same shape with `out[i, j] = tf[i, j] * idf[j]`, where:
  - `tf[i, j]` is `counts[i, j]` divided by the sum of row `i`, or `0` if that row sums to `0`
  - `df[j]` is the number of rows with `counts[i, j] > 0`
  - `idf[j] = ln((1 + n) / (1 + df[j])) + 1`

  It must emit no NumPy warnings, and `n = 0` is allowed.
- **`normalize_rows(x, eps=1e-12) -> ndarray`**: `x` is `(n, d)`. Divide each row by its L2 norm, so every row has norm 1. A row whose norm is below `eps` is divided by `eps` instead, so all-zero rows stay all-zero and never become `nan`.

Constraints:
- `tfidf` and `normalize_rows` must not use Python loops, comprehensions, `map`, or `np.vectorize` and friends. `build_vocab` and `bag_of_words` process strings, so loops are fine there.
- No function may modify its inputs.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/03-vector-search/tests/test_m1_broadcasting.py
```

When it's green, ask for a Review.
