# P2 · M2 · Retry with backoff

LLM APIs fail all the time for reasons that go away on their own: a rate limit (HTTP 429), an overloaded server, a dropped connection. The standard answer is to **retry** after a pause, and to make each pause longer than the last (**exponential backoff**), so a struggling server gets room to recover. In this Milestone you build `@retry(...)`, a decorator that takes arguments.

## Concept

### Exceptions

Python's `try`/`except` is TypeScript's `try`/`catch`, but you choose *which* exceptions to catch by class:

```python
try:
    value = int("abc")
except ValueError as e:          # only catches ValueError (and its subclasses)
    print("bad number:", e)
except (KeyError, IndexError):   # a tuple catches any of several classes
    ...
```

- Exceptions are classes in a hierarchy. `ConnectionError` and `TimeoutError` are both subclasses of `OSError`, so `except OSError` catches both. `isinstance(err, OSError)` checks the same relationship, and `isinstance` also accepts a tuple of classes.
- Almost everything you'd want to catch inherits from `Exception`. `KeyboardInterrupt` (Ctrl+C) and `SystemExit` inherit from `BaseException` but *not* `Exception`, so `except Exception` deliberately lets them through.
- Inside an `except` block, a bare `raise` re-raises the exception being handled: the same object, with its original traceback.
- An exception that no `except` matches keeps propagating up to the caller.

```python
class PaymentDeclined(Exception):    # your own exception class: just subclass Exception
    pass
```

### Decorators with arguments

`@log_calls` passes the function straight to `log_calls`. With arguments, `@tag("beta")` first *calls* `tag("beta")`, and whatever that returns is used as the decorator:

```python
@tag("beta")
def search(q): ...

# is exactly:
search = tag("beta")(search)
```

So a decorator with arguments is a function that **returns a decorator**. That makes three layers of functions:

```python
import functools

def repeat(n: int):                      # layer 1: takes the arguments, returns a decorator
    def decorator(func):                 # layer 2: takes the function, returns the wrapper
        @functools.wraps(func)
        def wrapper(*args, **kwargs):    # layer 3: runs on every call
            result = None
            for _ in range(n):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator

@repeat(3)
def beep() -> None:
    print("beep")

beep()                                   # prints "beep" three times
```

Each layer is a closure over the one outside it, so `wrapper` can still see `n` and `func`. Code in layer 1 runs once, at `@repeat(3)`. That is the place to validate the arguments, so a mistake like `@repeat(-1)` fails immediately, not on the first call.

### Keyword-only parameters

A bare `*` in a parameter list makes every parameter after it **keyword-only**:

```python
def connect(host: str, *, timeout: float = 5.0) -> None: ...

connect("db", timeout=2)     # fine
connect("db", 2)             # TypeError: timeout must be named
```

It keeps call sites readable: `retry(times=5, base_delay=0.5)` instead of `retry(5, 0.5)`.

### Making time testable

A retry that really sleeps would make every test take seconds. The fix is the same as in TypeScript: **inject the dependency**. If the function takes a `sleep` parameter that defaults to `time.sleep`, production code gets real pauses, and a test passes a fake that just records the delays it was asked for:

```python
def wait_then_go(sleep=time.sleep):
    sleep(2.0)
    return "go"

delays = []
wait_then_go(sleep=delays.append)   # returns instantly; delays == [2.0]
```

### Exponential backoff

With a base delay `b` and a growth factor `f`, the pauses between attempts are `b, b·f, b·f², ...`. With `b = 0.1` and `f = 2` that's `0.1, 0.2, 0.4, 0.8` seconds. (Production code also adds random *jitter* so that many clients don't all retry at the same moment. Not needed here.)

## Learn

- [Real Python: Primer on Python Decorators](https://realpython.com/primer-on-python-decorators/), the section "Decorators With Arguments".
- [Python tutorial ch. 8, "Errors and Exceptions"](https://docs.python.org/3/tutorial/errors.html), sections 8.1–8.6.

## Reference

[Built-in exceptions and their hierarchy](https://docs.python.org/3/library/exceptions.html#exception-hierarchy), [`time.sleep`](https://docs.python.org/3/library/time.html#time.sleep), [`functools.wraps`](https://docs.python.org/3/library/functools.html#functools.wraps).

## Instructions

Implement `retry` in `batch_runner/decorators.py`.

### `retry(times=3, *, exceptions=(Exception,), base_delay=0.1, backoff=2.0, sleep=time.sleep)`
A decorator with arguments, always used with parentheses: `@retry()`, `@retry(times=5, ...)`.
- `times` is the maximum number of **attempts** (calls to the function), not retries.
- When an attempt raises an exception that is an instance of `exceptions` (a single exception class, or a tuple of them) and attempts remain, call `sleep(delay)` and try again. The delays are `base_delay * backoff ** k` for `k = 0, 1, 2, ...`. With the defaults that is `0.1, 0.2, 0.4, ...`.
- After the final attempt fails, re-raise **the same exception object** that the last attempt raised. Do not sleep after the final attempt.
- An exception that does not match `exceptions` propagates immediately: no sleep, no retry.
- Each call of the decorated function starts with a fresh set of attempts and a fresh backoff.
- `times < 1` or `base_delay < 0` raises `ValueError` when `retry(...)` is called, before any function is decorated.
- The decorated function preserves `__name__`, `__doc__` and `__wrapped__`, passes all arguments through and returns the function's return value.

M1's tests must still pass, and pyright must report no errors for `batch_runner/`.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/02-batch-runner/tests/test_m2_retry.py
uv run pytest phases/00-python-for-ai/projects/02-batch-runner     # every Milestone so far
uv run pyright phases/00-python-for-ai/projects/02-batch-runner/batch_runner
```

Then ask for a Review.
