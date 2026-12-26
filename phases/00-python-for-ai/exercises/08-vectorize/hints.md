# Hints: 08 · Vectorize it

<details><summary>Hint 1: why <code>X[:, None, :] - Y[None, :, :]</code> fails the memory test</summary>

It is correct, and it is the obvious broadcasting answer, but it materialises an `(n, m, d)` array. The trick is to never form the differences at all.
</details>

<details><summary>Hint 2: the expansion</summary>

`||x - y||² = ||x||² - 2 x·y + ||y||²`. Every `x·y` for all pairs at once is a single matrix product.
</details>

<details><summary>Hint 3: shapes for the expansion</summary>

`||X[i]||²` for all `i` has shape `(n,)`, and you need it as a column `(n, 1)`. `||Y[j]||²` needs to be a row `(1, m)`. `X @ Y.T` is `(n, m)`. Then broadcasting finishes the job.
</details>

<details><summary>Hint 4: clamping</summary>

`np.maximum(D, 0)` (or `np.clip`) fixes the tiny negatives. For cosine, clip into `[-1, 1]`.
</details>

<details><summary>Hint 5: cosine without dividing by zero</summary>

Normalize the rows first (Exercise 07's `normalize_rows`, where zero rows stay zero). Then cosine similarity is just a matrix product.
</details>

<details><summary>Hint 6: stable tie-breaking</summary>

`np.argsort`'s default algorithm is not stable. Pass `kind="stable"` so equal distances keep their original index order.
</details>
