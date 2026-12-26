# 06 · asyncio

An LLM call spends most of its time waiting on the network. Running calls concurrently, with a cap so you don't hit rate limits, is one of the most common jobs in AI engineering.

## Concept

- `async def` defines a **coroutine function**. Calling it returns a coroutine object and runs nothing. `await` runs it, and while it waits (on I/O, or `asyncio.sleep`) the event loop runs other tasks. It is the same model as JavaScript's `async`/`await`, with one difference: a coroutine does not start until it is awaited or wrapped in a task. A JS `Promise` starts immediately.
- `asyncio.run(main())` starts the event loop from synchronous code.
- `asyncio.gather(*aws)` awaits many concurrently and returns results in argument order, like `Promise.all`. `return_exceptions=True` turns exceptions into results, like `Promise.allSettled`.
- `asyncio.TaskGroup` (3.11+) is the structured way to run many tasks.
- `asyncio.Semaphore(n)` caps how many tasks can be inside `async with sem:` at once.
- `asyncio.wait_for(aw, timeout)` and `asyncio.timeout(seconds)` cancel an operation that takes too long and raise `TimeoutError`.
- An **async generator** (`async def` with `yield`) is consumed with `async for`.

Read: [asyncio "Coroutines and Tasks"](https://docs.python.org/3/library/asyncio-task.html) (whole page) and [`asyncio.Semaphore`](https://docs.python.org/3/library/asyncio-sync.html#asyncio.Semaphore). *Fluent Python* ch. 21 if you have it.

## Instructions

Implement in `solution.py`. A **client** is any object with an async method `complete(prompt: str) -> str` (see the `Client` protocol in the starter).

### `async fetch_all(client, prompts, *, max_concurrency=5, timeout=None) -> list[str | Exception]`
Sends every prompt to `client.complete` and collects the outcomes.
- The result list has one entry per prompt, **in the same order as `prompts`**, regardless of which call finishes first.
- An entry is the returned string, or, if that call raised an `Exception`, the exception object itself. One failure never stops the others.
- At most `max_concurrency` calls are in progress at any moment, and the limit is actually used: with enough prompts, `max_concurrency` calls run at the same time.
- `timeout` (seconds, or `None` for no limit) applies to **each call separately**. A call that exceeds it is cancelled, and its entry is a `TimeoutError` instance.
- `max_concurrency < 1` raises `ValueError`. An empty `prompts` returns `[]`.

### `async with_fallback(primary, fallback, prompt, *, timeout) -> str`
Tries `primary`, and falls back on failure.
- Returns `await primary.complete(prompt)` if it succeeds within `timeout` seconds. `fallback` is not called.
- If the primary call raises an `Exception`, or exceeds `timeout` (in which case it must be cancelled), returns `await fallback.complete(prompt)`. The fallback call has no timeout.
- If the fallback also raises, that exception propagates.

### `abatched(source, n) -> AsyncIterator[list[T]]`
The async version of Exercise 03's `batched`. It groups the items of an async iterable into lists of length `n`, and the last list may be shorter. Use it as `async for batch in abatched(stream, 3):`.
- `n < 1` raises `ValueError` **at the moment `abatched(...)` is called**.
- Lazy: producing one batch pulls at most `n` items from `source`.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/06-asyncio
```

Tests use real (tiny) sleeps, so this Exercise takes about a second to run.
