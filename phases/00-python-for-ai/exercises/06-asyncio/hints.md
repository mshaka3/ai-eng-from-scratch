# Hints: 06 · asyncio

<details><summary>Hint 1: one helper per prompt</summary>

Write an inner `async def one(prompt)` that handles a single prompt completely: it waits for the concurrency limit, applies the timeout, and turns any exception into a return value. Then run one `one(p)` per prompt concurrently.
</details>

<details><summary>Hint 2: keeping input order</summary>

`asyncio.gather(*coros)` returns results in the order you passed the coroutines, not in completion order.
</details>

<details><summary>Hint 3: limiting concurrency</summary>

Create one `asyncio.Semaphore(max_concurrency)` per `fetch_all` call and do the client call inside `async with sem:`.
</details>

<details><summary>Hint 4: a timeout of <code>None</code></summary>

Both `asyncio.wait_for(aw, None)` and `asyncio.timeout(None)` mean "no timeout", so you don't need a special case.
</details>

<details><summary>Hint 5: catching vs. cancelling</summary>

`except Exception as e: return e` captures failures, including `TimeoutError`. `asyncio.CancelledError` is not an `Exception` subclass, so cancellation still works.
</details>

<details><summary>Hint 6: eager validation for an async generator</summary>

Same trick as Exercise 03: `abatched` is a plain `def` that validates `n`, then returns a call to an inner `async def` generator. Inside it, use `async for item in source:` and yield whenever the batch fills up.
</details>
