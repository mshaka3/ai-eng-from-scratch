# P2 · M4 · Timeouts, fallbacks and a usage report

In production, some calls never answer, and sometimes a whole provider goes down. A batch job must not hang on the first and must not crash on the second. In this Milestone you put a **timeout** on every call, **fall back** to a second client when the first fails, record a typed **result** for every prompt, and report what happened.

## Concept

### Timeouts and cancellation

```python
import asyncio

async def slow_answer() -> str:
    await asyncio.sleep(10)
    return "42"

async def main() -> None:
    try:
        answer = await asyncio.wait_for(slow_answer(), timeout=0.5)
    except TimeoutError:
        print("gave up after 0.5 s")

asyncio.run(main())
```

`asyncio.wait_for(aw, timeout)` runs `aw`, and if it hasn't finished after `timeout` seconds it **cancels** it and raises `TimeoutError`. `timeout=None` means no limit. `async with asyncio.timeout(seconds):` does the same for a whole block.

Cancelling a coroutine raises `asyncio.CancelledError` *inside* it, at the `await` where it is paused, so its `finally` blocks and `async with` exits still run. In TypeScript a `Promise` can't be cancelled at all (you need an `AbortController`). In Python, cancellation is built in.

`CancelledError` inherits from `BaseException`, not `Exception`. So `except Exception` won't swallow a cancellation, which is what you want: when something cancels your task, it should stop.

### Errors as values

`run_all` in M3 returned `str | Exception` and left the caller to sort out which was which. A small dataclass is clearer: one record per input, with named fields for the outcome. (P1 M1 teaches dataclasses in depth.)

```python
from dataclasses import dataclass

@dataclass
class Delivery:
    parcel: str
    signed_by: str | None = None
    problem: Exception | None = None

    @property
    def delivered(self) -> bool:      # a computed attribute: `d.delivered`, no parentheses
        return self.problem is None
```

`@property` turns a method into a read-only attribute, like a `get delivered()` getter in a TS class.

### Shared counters in async code

Every coroutine runs on the same thread, and the loop switches between them only at an `await`. So `usage.calls += 1` with no `await` in the middle can never be interrupted halfway, and coroutines can safely share one counter object. (Threads are a different story.)

## Learn

- [A Conceptual Overview of asyncio](https://docs.python.org/3/howto/a-conceptual-overview-of-asyncio.html), if you haven't finished it.
- [Real Python: Data Classes in Python](https://realpython.com/python-data-classes/), the basic sections, if you haven't done P1 M1 yet.

## Reference

[`asyncio.wait_for`](https://docs.python.org/3/library/asyncio-task.html#asyncio.wait_for), [`asyncio.timeout`](https://docs.python.org/3/library/asyncio-task.html#asyncio.timeout), [Task cancellation](https://docs.python.org/3/library/asyncio-task.html#task-cancellation), [`property`](https://docs.python.org/3/library/functions.html#property), [`dataclasses`](https://docs.python.org/3/library/dataclasses.html).

## Instructions

Implement in `batch_runner/resilience.py`. The `Result` and `Usage` dataclasses are already declared in the starter; don't change their fields.

### `Result.ok`
A property: `True` when `error` is `None`, otherwise `False`. An empty `text` is still a success.

### `async with_fallback(primary, fallback, prompt, *, timeout=None) -> str`
- Returns `await primary.complete(prompt)` if it succeeds. `fallback` is not called.
- If the primary call raises an `Exception` or runs longer than `timeout` seconds (in which case it is cancelled), returns `await fallback.complete(prompt)`.
- `timeout` applies to **each call separately**, the fallback call included. `None` means no limit.
- If the fallback call also fails, its exception propagates (`TimeoutError` if it timed out).
- A `timeout` that is not `None` and is `<= 0` raises `ValueError` before any call is made.

### `async run_batch(primary, prompts, *, fallback=None, timeout=None, max_concurrency=5) -> tuple[list[Result], Usage]`
Runs every prompt and never raises because of a failed call.
- Returns one `Result` per prompt, in the same order as `prompts`, with `result.prompt` set to that prompt.
- For each prompt, call `primary` (with the timeout). On success the result has `text` set and `used_fallback=False`.
- If the primary call fails (raises an `Exception` or times out):
  - without a `fallback`, the result has `error` set to that exception (a `TimeoutError` on timeout);
  - with a `fallback`, call it (with the same timeout) and set `used_fallback=True`. The result has the fallback's `text`, or the fallback's exception as `error`.
- Exactly one of `text` and `error` is set on every result.
- `timeout` applies to each call separately, not to the batch as a whole. A timed-out call is cancelled.
- At most `max_concurrency` prompts are in progress at any moment, counting both primary and fallback calls, and the limit is actually used.
- The returned `Usage` counts:
  - `calls`: client calls made (primary and fallback together);
  - `timeouts`: calls that timed out;
  - `fallbacks`: prompts for which the fallback was called;
  - `failures`: results that have an `error`.
- `max_concurrency < 1`, or a `timeout` that is not `None` and is `<= 0`, raises `ValueError` before any call is made.

Earlier Milestones' tests must still pass, and pyright must report no errors for `batch_runner/`.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/02-batch-runner/tests/test_m4_resilience.py
uv run pytest phases/00-python-for-ai/projects/02-batch-runner     # the whole Project
uv run pyright phases/00-python-for-ai/projects/02-batch-runner/batch_runner
```

Then ask for a Review.
