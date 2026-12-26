# 04 · Decorators

LLM APIs fail transiently (rate limits, timeouts), and calls are slow and cost money. Decorators add retries, counting and caching around any function without touching its code.

## Concept

- Functions are values: you can pass them around, return them, and set attributes on them (`f.calls = 0`).
- A **closure** is an inner function that remembers variables from the function that created it.
- A **decorator** is a function that takes a function and returns a replacement, usually a *wrapper* that calls the original. `@deco` above `def f` means `f = deco(f)`.
- A **decorator with arguments** (`@retry(times=3)`) is a function that *returns* a decorator. `@retry(times=3)` means `f = retry(times=3)(f)`.
- `functools.wraps` copies the original's name, docstring and other metadata onto the wrapper, and sets `wrapper.__wrapped__`.
- `*args, **kwargs` lets a wrapper accept and forward any arguments.

Read: [Real Python, "Primer on Python Decorators"](https://realpython.com/primer-on-python-decorators/) and [`functools.wraps`](https://docs.python.org/3/library/functools.html#functools.wraps). *Fluent Python* ch. 9 if you have it.

## Instructions

Implement in `solution.py`. Every decorator must preserve the decorated function's `__name__`, `__doc__` and `__wrapped__`, pass all positional and keyword arguments through, and return the function's return value.

### `count_calls`
A decorator without arguments, used as `@count_calls`.
- The wrapper has an integer attribute `calls`, starting at `0` and increasing by 1 on every call, including calls that raise.
- Each decorated function has its own independent counter.

### `retry(times=3, *, exceptions=(Exception,), base_delay=0.1, factor=2.0, sleep=time.sleep)`
A decorator with arguments, always used with parentheses: `@retry()`, `@retry(times=5, ...)`.
- `times` is the maximum number of **attempts** (calls to the function), not retries.
- When an attempt raises an exception that is an instance of `exceptions` (a single exception class, or a tuple of them) and attempts remain, call `sleep(delay)` and try again. Delays are `base_delay * factor ** k` for `k = 0, 1, 2, ...`. With the defaults that is `0.1, 0.2, 0.4, ...`.
- After the final attempt fails, re-raise **the same exception object** that the last attempt raised. Do not sleep after the final attempt.
- An exception that does not match `exceptions` propagates immediately: no sleep, no retry.
- Each call of the decorated function starts with a fresh set of attempts.
- `times < 1` or `base_delay < 0` raises `ValueError` when `retry(...)` is called.

### `memoize`
A decorator without arguments that caches results by arguments.
- Calling with the same arguments as an earlier successful call returns the cached result without calling the function. Keyword arguments match regardless of their order: `f(a=1, b=2)` and `f(b=2, a=1)` are the same call.
- Every result is cached, including `None`, `0`, `False` and `""`.
- A call that raises is not cached: the next identical call runs the function again.
- Unhashable arguments raise `TypeError`.
- The wrapper has integer attributes `hits` and `misses` (a miss is any call that runs the function, including calls that raise) and a method `cache_clear()` that empties the cache and resets both counters to 0.
- `functools.lru_cache` and `functools.cache` may not be used.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/04-decorators
```
