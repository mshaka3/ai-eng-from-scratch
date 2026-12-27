# M2 · Protocols

Code that talks to a model shouldn't care *which* model it gets: OpenAI, Anthropic, a local model, or a fake one that tests use to run offline and for free. Here you define the interface once and write two clients that satisfy it without inheriting from anything.

## Concept

The examples use payments instead of LLMs.

### 1. Duck typing

Python doesn't check types at runtime unless you ask it to. A function that calls `x.charge(10)` works with *any* object that has a `charge` method: "if it walks like a duck and quacks like a duck, it's a duck". That's flexible, but nothing tells a reader (or pyright) what the function actually needs.

### 2. `typing.Protocol`

A Protocol writes that requirement down. It works like a TypeScript `interface`:

```python
from typing import Protocol

class PaymentGateway(Protocol):
    def charge(self, cents: int) -> str: ...      # `...` = no body; only the signature matters
    def refund(self, charge_id: str) -> None: ...

class Stripeish:                                  # note: no `(PaymentGateway)`, no inheritance
    def charge(self, cents: int) -> str:
        return f"ch_{cents}"

    def refund(self, charge_id: str) -> None:
        print("refunded", charge_id)

def checkout(gateway: PaymentGateway, cents: int) -> str:
    return gateway.charge(cents)

checkout(Stripeish(), 500)                        # pyright accepts this: Stripeish matches
```

In TS:

```ts
interface PaymentGateway { charge(cents: number): string; refund(id: string): void }
class Stripeish { charge(cents: number) { return `ch_${cents}` }; refund(id: string) {} }
```

TypeScript accepts `Stripeish` wherever a `PaymentGateway` is expected because its *shape* matches. That is called **structural typing**, and Protocols bring it to Python. The other style, where a class must explicitly inherit from a base class, is *nominal typing*. Protocols let a third-party class you can't edit still satisfy your interface.

### 3. `@runtime_checkable`

By default a Protocol exists only for type checkers. Decorating it with `@runtime_checkable` also makes `isinstance` work:

```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class PaymentGateway(Protocol):
    def charge(self, cents: int) -> str: ...
    def refund(self, charge_id: str) -> None: ...

isinstance(Stripeish(), PaymentGateway)   # True
isinstance("text", PaymentGateway)        # False
```

The runtime check only verifies that the methods **exist**, not their signatures.

### 4. Custom exceptions

An exception type is just a class that inherits from `Exception`. The docstring is enough of a body:

```python
class CardDeclined(Exception):
    """Raised when the bank says no."""

raise CardDeclined("insufficient funds")
```

A specific exception type lets callers catch exactly the failure they expect (`except CardDeclined:`) without also catching unrelated bugs.

### 5. Iterators, briefly

Python's `for` loop works on any **iterable**: lists, tuples, strings, dicts, files. Calling `iter(x)` on an iterable gives an **iterator**, an object that hands out one item per `next()` call and raises `StopIteration` at the end:

```python
it = iter(["a", "b"])
next(it)        # "a"
next(it)        # "b"
next(it)        # StopIteration
```

`collections.abc.Iterator[str]` is the type of "an iterator of strings". For this Milestone, any way of returning one is fine. M3 teaches the idiomatic way: generators.

### 6. Copying vs. keeping a reference

Lists are passed by reference, as in JS. If you store a list someone passed you and they later change it, your stored copy changes too. `list(x)` and `tuple(x)` make a new, separate sequence from any iterable, including generators and other one-shot iterators.

## Learn

- [mypy: Protocols and structural subtyping](https://mypy.readthedocs.io/en/stable/protocols.html): short and example-driven. Read up to "Recursive protocols".
- [Real Python: Python Protocols](https://realpython.com/python-protocol/) for a longer walkthrough.
- [Python tutorial: User-defined Exceptions](https://docs.python.org/3/tutorial/errors.html#user-defined-exceptions).

## Reference

[`typing.Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol), [`collections.abc.Iterator`](https://docs.python.org/3/library/collections.abc.html#collections.abc.Iterator).

## Instructions

Implement in `chat_toolkit/client.py`. `messages` is always a sequence (a list or a tuple) of `Message`.

### `LLMClient`
A **runtime-checkable Protocol** with two methods:
- `complete(self, messages: Sequence[Message]) -> str`: the model's full reply.
- `stream(self, messages: Sequence[Message]) -> Iterator[str]`: the same reply, as an iterator of text chunks that join to the full reply.

Any object with both methods is an `LLMClient`. Neither `FakeClient` nor `EchoClient` may inherit from it.

### `ScriptExhausted`
Already defined in the starter: the exception `FakeClient` raises when it has no replies left.

### `FakeClient(replies, chunk_size=3)`
A scripted client for tests: it returns pre-written replies, in order, and records what it was sent.
- `replies` is any iterable of strings. The client keeps its own copy, so later changes to the caller's list don't affect it.
- Each call to `complete` or `stream` uses up the next reply; the two methods share one script. When no replies are left, the call raises `ScriptExhausted`.
- `calls` is a list with one entry per call that got a reply: a **tuple** of the messages it was sent, as they were at call time. Calls that raise `ScriptExhausted` are not recorded.
- `stream` yields the reply in consecutive pieces of `chunk_size` characters; the last may be shorter. An empty reply yields nothing.
- `chunk_size < 1` raises `ValueError` when the client is created.

### `EchoClient()`
A toy client for demos.
- `complete` returns `"You said: "` followed by the content of the most recent `USER` message. If there is no user message, it raises `ValueError`.
- `stream` returns an iterator whose chunks join to exactly what `complete` returns.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m2_client.py
```

When it's green, ask for a Review.
