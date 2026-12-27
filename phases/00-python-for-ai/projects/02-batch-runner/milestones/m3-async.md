# P2 · M3 · Concurrent calls with asyncio

An LLM call spends almost all of its time waiting on the network. Sending 1,000 prompts one after another wastes that waiting time. Sending all 1,000 at once gets you rate-limited. In this Milestone you run calls **concurrently, with a cap** on how many are in flight. It is one of the most common jobs in AI engineering.

## Concept

### Same idea as JavaScript, one big difference

You already know `async`/`await` from TypeScript, and Python's model is the same: one thread, an **event loop**, and functions that pause at `await` while something else runs.

```python
import asyncio

async def brew(kind: str) -> str:      # a *coroutine function*
    await asyncio.sleep(1)             # pauses this coroutine; the loop runs others meanwhile
    return f"{kind} coffee"

async def main() -> None:
    cup = await brew("black")          # runs brew to completion, ~1 s
    print(cup)

asyncio.run(main())                    # start the event loop from normal (sync) code
```

**The big difference:** calling `brew("black")` runs *nothing*. It returns a coroutine object, a paused computation, that only starts when it is awaited or scheduled. A JS `Promise` starts the moment you create it. In Python, forgetting `await` gives you a warning that the coroutine was "never awaited", and the work never happens.

There is also no top-level `await` in a script. `asyncio.run(main())` is the entry point.

### Running many at once: `gather`

```python
async def main() -> None:
    cups = await asyncio.gather(brew("black"), brew("latte"), brew("mocha"))
    print(cups)        # ['black coffee', 'latte coffee', 'mocha coffee'], after ~1 s, not 3
```

`asyncio.gather(*coros)` is `Promise.all`. It schedules all of them, waits for all of them, and returns results **in the order you passed them in**, not the order they finished. By default the first exception propagates out of `gather`. With `return_exceptions=True`, exceptions are returned in place as values instead, like `Promise.allSettled`. You can also catch exceptions *inside* each coroutine and return whatever you like.

`gather(*coros)` uses the `*` spread from M1. To gather a list built in a comprehension: `await asyncio.gather(*(brew(k) for k in kinds))`.

### Never block the loop

`asyncio.sleep(1)` pauses one coroutine. `time.sleep(1)` freezes the **whole thread**, so nothing else runs. Inside `async def`, only `await` things that are async.

### Limiting concurrency: `Semaphore`

A **semaphore** holds `n` permits. `async with sem:` takes one (waiting if none are free) and gives it back when the block ends, even if the block raises:

```python
sem = asyncio.Semaphore(2)

async def use_machine(kind: str) -> str:
    async with sem:                    # at most 2 coroutines inside this block at once
        return await brew(kind)
```

`async with` is the async version of `with`. (P1 covers `with` and context managers in depth.)

### Async generators and `async for`

An `async def` containing `yield` is an **async generator**. It is like a JS `async function*`: each item may take some waiting to produce, and you consume it with `async for`:

```python
async def ticks(n: int):
    for i in range(n):
        await asyncio.sleep(0.1)
        yield i

async def main() -> None:
    async for t in ticks(3):
        print(t)                       # 0, 1, 2, each after 0.1 s
```

Like a normal generator, the body runs only as items are requested. To get one item by hand: `await anext(gen)`.

A generator function's body doesn't run until the first item is requested, so an argument check written inside it is *also* delayed. If you need it to fail at call time, use a plain `def` that validates and then returns the generator.

## Learn

- [A Conceptual Overview of asyncio](https://docs.python.org/3/howto/a-conceptual-overview-of-asyncio.html): what the event loop, coroutines and tasks actually are. Read this first.
- [Real Python: Async IO in Python](https://realpython.com/async-io-python/).
- *Fluent Python* ch. 21 if you have it.

## Reference

[Coroutines and Tasks](https://docs.python.org/3/library/asyncio-task.html) (especially `gather`), [`asyncio.Semaphore`](https://docs.python.org/3/library/asyncio-sync.html#asyncio.Semaphore), [asynchronous generator functions](https://docs.python.org/3/reference/expressions.html#asynchronous-generator-functions), [`anext`](https://docs.python.org/3/library/functions.html#anext).

## Instructions

Implement in `batch_runner/runner.py`. A **client** is any object with an async method `complete(prompt: str) -> str`. The `AsyncLLMClient` Protocol in the starter describes it.

### `async run_all(client, prompts, *, max_concurrency=5) -> list[str | Exception]`
Sends every prompt to `client.complete` and collects the outcomes.
- The result list has one entry per prompt, **in the same order as `prompts`**, regardless of which call finishes first.
- An entry is the returned string or, if that call raised an `Exception`, the exception object itself. One failure never stops the other calls.
- At most `max_concurrency` calls are in progress at any moment, and the limit is actually used: with enough prompts, `max_concurrency` calls run at the same time.
- `max_concurrency < 1` raises `ValueError`. An empty `prompts` returns `[]`.

### `abatched(source, n) -> AsyncIterator[list[T]]`
Groups the items of an async iterable into lists of length `n`, and the last list may be shorter. It is used as `async for batch in abatched(stream, 3):`, for example to send a stream of prompts to an API that takes batches.
- `n < 1` raises `ValueError` **at the moment `abatched(...)` is called**, not when iteration starts.
- Lazy: producing one batch pulls at most `n` items from `source`.
- Each batch is a new `list`.

Earlier Milestones' tests must still pass, and pyright must report no errors for `batch_runner/`.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/02-batch-runner/tests/test_m3_async.py
uv run pyright phases/00-python-for-ai/projects/02-batch-runner/batch_runner
```

The tests use real (tiny) sleeps, so they take about a second. Then ask for a Review.
