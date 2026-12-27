# Hints: P2 · M3 · Concurrent calls with asyncio

Open one hint at a time.

<details><summary>Hint 1: one helper per prompt</summary>

Write an inner `async def one(prompt)` that handles a single prompt completely: it waits for the concurrency limit, makes the call, and turns any exception into a return value. Then run one `one(p)` per prompt concurrently.
</details>

<details><summary>Hint 2: keeping input order</summary>

`asyncio.gather(*coros)` returns results in the order you passed the coroutines, not in completion order.
</details>

<details><summary>Hint 3: limiting concurrency</summary>

Create one `asyncio.Semaphore(max_concurrency)` per `run_all` call, outside `one`, and make the client call inside `async with sem:`. A semaphore created inside `one` would give every prompt its own private limit.
</details>

<details><summary>Hint 4: capturing exceptions</summary>

`except Exception as e: return e` inside `one`. `asyncio.CancelledError` is not an `Exception` subclass, so cancellation still works.
</details>

<details><summary>Hint 5: eager validation for an async generator</summary>

`abatched` is a plain `def` that validates `n`, then returns a call to an inner `async def` generator. Inside it, use `async for item in source:`, and yield whenever the batch fills up. Don't forget the leftover items at the end.
</details>
