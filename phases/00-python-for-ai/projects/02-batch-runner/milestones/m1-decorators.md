# P2 · M1 · Decorators

LLM calls are slow and cost money. Before you call an API thousands of times, you want to know how often you call it, and you don't want to pay twice for the same answer. In this Milestone you build two **decorators**: one counts calls, the other caches results. Both work on any function without changing its code.

## Concept

### Functions are values

As in TypeScript, a Python function is an ordinary value. You can store it, pass it to another function and return it from one:

```python
def shout(text: str) -> str:
    return text.upper()

say = shout                  # no call, no parentheses: `say` is the same function object
say("hi")                    # "HI"

def apply_twice(f, x):
    return f(f(x))

apply_twice(lambda s: s + "!", "hey")   # "hey!!"  (`lambda` is Python's arrow function)
```

A function is also an object, so it has attributes such as `shout.__name__` (`"shout"`) and `shout.__doc__` (its docstring). You can even add your own: `shout.label = "loud"`.

### Closures

A function defined inside another function can read the outer function's variables, even after the outer function has returned. That inner function is a **closure**, exactly as in JavaScript:

```python
def make_multiplier(factor: int):
    def multiply(x: int) -> int:
        return x * factor            # `factor` comes from the enclosing call
    return multiply

triple = make_multiplier(3)
triple(5)                            # 15
```

There is one difference from JavaScript. Assigning to a name inside a function makes it a *new local variable*. To **rebind** a variable from the enclosing function, declare it `nonlocal`:

```python
def make_accumulator():
    total = 0
    def add(x: int) -> int:
        nonlocal total               # without this line: UnboundLocalError
        total += x
        return total
    return add

acc = make_accumulator()
acc(5), acc(10)                      # (5, 15)
```

You don't need `nonlocal` to *mutate* an object the closure can see, such as `items.append(x)` on an outer list or `cache[k] = v` on an outer dict. You only need it to make the name point somewhere new.

Each call of `make_accumulator()` creates a fresh `total`, so two accumulators never share state.

### Accepting any arguments: `*args` and `**kwargs`

```python
def show(*args, **kwargs):
    print(args, kwargs)

show(1, 2, sep="-")          # (1, 2) {'sep': '-'}
```

`*args` collects extra positional arguments into a **tuple** (like TS's `...args`). `**kwargs` collects keyword arguments into a **dict**. The same syntax in a *call* spreads them back out: `f(*args, **kwargs)` calls `f` with exactly the arguments that were collected. That is how a wrapper forwards whatever it was given.

### Decorators

A **decorator** is a function that takes a function and returns a replacement for it. The replacement is usually a closure, called the *wrapper*, that calls the original and does something before or after:

```python
def log_calls(func):
    def wrapper(*args, **kwargs):
        print(f"calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper

@log_calls                   # exactly the same as writing `greet = log_calls(greet)` after the def
def greet(name: str) -> str:
    return f"hello {name}"

greet("ada")                 # prints "calling greet", returns "hello ada"
```

In TypeScript you'd write `const greet = logCalls((name) => ...)`. Python's `@` line is only syntax for that reassignment. Note that the decorator runs **once**, when the function is defined. The wrapper runs on every call.

### `functools.wraps`

After decoration, `greet` *is* the wrapper, so `greet.__name__` is `"wrapper"` and its docstring is gone. That breaks debugging, logs and documentation tools. `@functools.wraps(func)` on the wrapper copies the original's name, docstring and other metadata onto it, and also sets `wrapper.__wrapped__ = func`:

```python
import functools

def log_calls(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        ...
    return wrapper
```

### Dict keys must be hashable

A cache is a dict from "the arguments" to "the result". Dict keys must be **hashable**: immutable values like `int`, `str`, `None`, and tuples of hashable values. Lists and dicts are not hashable, so `{[1, 2]: "x"}` raises `TypeError`. TypeScript's `Map` compares object keys by identity; a Python dict compares keys by *value*, which is why they must not change.

### Typing a function that has attributes

Pyright knows what a function is, and a function has no `calls` attribute. So it reports an error on `wrapper.calls = 0`. To describe "a callable with extra attributes", the starter declares a **Protocol**, which is Python's version of a TS interface:

```python
class Labelled(Protocol):
    label: str
    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...
```

`typing.cast(Labelled, f)` tells the type checker "treat `f` as a `Labelled`". It does nothing at runtime; it is TypeScript's `f as Labelled`.

## Learn

- [Real Python: Primer on Python Decorators](https://realpython.com/primer-on-python-decorators/): read up to, but not including, "Decorators With Arguments" (that's M2).
- [Real Python: Python Inner Functions](https://realpython.com/inner-functions-what-are-they-good-for/), the sections on closures.
- [Python tutorial 4.9, "More on Defining Functions"](https://docs.python.org/3/tutorial/controlflow.html#more-on-defining-functions): keyword arguments, `*args` and `**kwargs`.
- *Fluent Python* ch. 9 if you have it.

## Reference

[`functools.wraps`](https://docs.python.org/3/library/functools.html#functools.wraps), [`typing.cast`](https://docs.python.org/3/library/typing.html#typing.cast), [`typing.Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol), [the `nonlocal` statement](https://docs.python.org/3/reference/simple_stmts.html#the-nonlocal-statement).

## Instructions

Implement `count_calls` and `memoize` in `batch_runner/decorators.py`. Both decorators must preserve the decorated function's `__name__`, `__doc__` and `__wrapped__`, pass all positional and keyword arguments through unchanged, and return the function's return value.

### `count_calls(func) -> Counted`
A decorator without arguments, used as `@count_calls`.
- The returned function has an integer attribute `calls`, starting at `0` and increasing by 1 on every call, including calls that raise.
- Each decorated function has its own independent counter.

### `memoize(func) -> Memoized`
A decorator without arguments that caches results by arguments.
- Calling with the same arguments as an earlier successful call returns the cached result without calling the function. Keyword arguments match regardless of their order: `f(a=1, b=2)` and `f(b=2, a=1)` are the same call.
- Every result is cached, including `None`, `0`, `False` and `""`.
- A call that raises is not cached: the next identical call runs the function again.
- Unhashable arguments raise `TypeError`.
- The returned function has integer attributes `hits` and `misses` (a miss is any call that runs the function, including calls that raise) and a method `cache_clear()` that empties the cache and resets both counters to `0`.
- Each decorated function has its own cache.
- `functools.lru_cache` and `functools.cache` may not be used.

Pyright must report no errors for `batch_runner/`.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/02-batch-runner/tests/test_m1_decorators.py
uv run pyright phases/00-python-for-ai/projects/02-batch-runner/batch_runner
```

Then ask for a Review.
