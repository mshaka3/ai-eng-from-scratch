# Hints: M2 · Similarity

Open one hint at a time.

<details><summary>Hint 1: cosine without dividing by zero</summary>

Normalize the rows first, with your M1 `normalize_rows`, where zero rows stay zero. Then cosine similarity is a single matrix product.
</details>

<details><summary>Hint 2: the expansion</summary>

`||x - y||² = ||x||² - 2 x·y + ||y||²`. Every `x·y` for all pairs at once is a single matrix product.
</details>

<details><summary>Hint 3: shapes for the expansion</summary>

`||X[i]||²` for all `i` has shape `(n,)`, and you need it as a column `(n, 1)`. `||Y[j]||²` needs to be a row `(1, m)`. `X @ Y.T` is `(n, m)`. Then broadcasting finishes the job.
</details>

<details><summary>Hint 4: clamping</summary>

`np.maximum(D, 0)` fixes the tiny negatives. `np.clip(S, -1, 1)` keeps cosines in range.
</details>

<details><summary>Hint 5: the <code>ValueError</code></summary>

Compare `X.shape[1]` with `Y.shape[1]` and `raise ValueError(...)` with a message that says both sizes. A good error message saves the next person (you) ten minutes.
</details>
