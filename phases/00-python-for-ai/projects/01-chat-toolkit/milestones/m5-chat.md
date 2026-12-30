# M5 · Chat loop

Time to put it together. A chat turn sends the history plus the new user message to a client, then records both the user message and the reply. A turn either happens completely or not at all. If the API call fails, or the user stops a streaming reply halfway, the conversation must look as if the turn never started; otherwise the next request would send a dangling user message with no reply. `ChatSession` then adds autosave, so a chat survives a restart.

## Concept

### 1. All-or-nothing updates

When an operation has several steps that can fail, don't change shared state until the last step that can fail has succeeded. Build everything you need in local variables first, then *commit* the change in one go at the end:

```python
def transfer(accounts: dict[str, int], src: str, dst: str, amount: int) -> None:
    new_src = accounts[src] - amount      # may raise KeyError: nothing changed yet
    new_dst = accounts[dst] + amount      # may raise KeyError: nothing changed yet
    if new_src < 0:
        raise ValueError("insufficient funds")
    accounts[src], accounts[dst] = new_src, new_dst   # commit: nothing below can fail
```

Compare that with changing `accounts[src]` first and then failing on `accounts[dst]`. You would need cleanup code to undo the first change, and cleanup code is easy to get wrong.

`[*a, x]` builds a **new** list with the items of `a` followed by `x`, leaving `a` untouched. It's like `[...a, x]` in JS.

### 2. A generator's life cycle

A generator can stop in three ways:

```python
def steps():
    print("start")
    yield 1
    yield 2
    print("after the last yield")   # only reached if the consumer asks for more after 2

g = steps()
next(g); next(g)
next(g)          # prints "after the last yield", raises StopIteration: (a) ran to the end
```

1. **It runs to the end.** Code after the last `yield` runs when the consumer asks for one more item. That's what `for` and `list()` do.
2. **An exception is raised inside it**, for example by something it called. The exception propagates out of `next()`, and code after that point never runs.
3. **The consumer stops early**: it `break`s out of a `for` loop, calls `g.close()`, or simply drops the generator. Python then raises `GeneratorExit` *at the paused `yield`*. Code after the loop doesn't run, but `finally:` blocks do.

```python
def careful():
    try:
        yield 1
        yield 2
        print("finished normally")
    finally:
        print("cleanup")             # runs in all three cases

g = careful()
next(g)
g.close()                            # prints "cleanup", not "finished normally"
```

So "after the loop" means *finished normally*, and `finally` means *finished in any way*. Choose the one that matches what you mean.

`yield from other` yields every item of `other`, one by one, like `for x in other: yield x`.

### 3. A dataclass that holds a Protocol

A dataclass field can have any type, including a Protocol: `client: LLMClient` accepts any object with the right methods. Dataclasses don't check field types at runtime (M1), but pyright does.

### 4. Paths

`pathlib.Path(p).exists()` tells you whether a file exists. `Path(p)` accepts both a `str` and a `Path`.

## Learn

- Re-read the "Generators" part of [Real Python: How to Use Generators and yield in Python](https://realpython.com/introduction-to-python-generators/), especially "How to Use Advanced Generator Methods" (`.close()`).
- [Python tutorial: Defining Clean-up Actions](https://docs.python.org/3/tutorial/errors.html#defining-clean-up-actions) (`finally`).

## Reference

[Yield expressions](https://docs.python.org/3/reference/expressions.html#yield-expressions), [`GeneratorExit`](https://docs.python.org/3/library/exceptions.html#GeneratorExit), [`pathlib.Path.exists`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.exists).

## Instructions

Implement in `chat_toolkit/chat.py`. `client` is any `LLMClient`; don't assume it's a `FakeClient`.

### `chat(client, conversation, text) -> Message`
One complete chat turn.
- The client's `complete` is called once, with the conversation's messages followed by a new `USER` message with content `text`.
- Then the user message and an `ASSISTANT` message holding the reply are appended to the conversation, and the assistant message is returned.
- If the client raises, the exception propagates and the conversation is unchanged.
- If `text` is not a `str`, `TypeError` is raised, the client is not called, and the conversation is unchanged.

### `chat_stream(client, conversation, text) -> Iterator[str]`
The streaming version of `chat`: a lazy iterator of the reply's chunks, for showing a reply as it is generated.
- Nothing happens until the first `next()`: in particular, the client is not called.
- The client's `stream` is called once, with the same messages `chat` would send, and its chunks are yielded one by one, as they arrive.
- After the last chunk has been yielded and the consumer asks for more, the user message and an `ASSISTANT` message whose content is all the chunks joined together are appended. Before that point the conversation is unchanged.
- If the client raises partway through, the exception propagates and the conversation is unchanged.
- If the consumer stops early (`break`, `.close()`), the conversation is unchanged.

### `ChatSession`
A **dataclass** with fields, in this order: `client: LLMClient`, `path: str | PathLike[str]`, `conversation: Conversation` (defaulting to a new empty conversation for every instance). It is a conversation that saves itself after every turn. The dataclass generates `__init__`, so delete the starter's.
- `send(text) -> str` runs one `chat` turn, saves the conversation to `path` (with `save_conversation`), and returns the reply's content.
  - If the turn fails, the exception propagates, and neither the conversation nor the file changes.
- `ChatSession.resume(client, path)` is a **classmethod**. If `path` exists, it returns a session holding the conversation loaded from it; a corrupt file raises as `load_conversation` does. If `path` doesn't exist, it returns a session with an empty conversation, and doesn't create the file.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m5_chat.py
# and the whole Project, which must stay green
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit
```

Try it for real too:

```python
from chat_toolkit.chat import ChatSession
from chat_toolkit.client import EchoClient

s = ChatSession.resume(EchoClient(), "demo.jsonl")
s.send("hello")              # run it twice, in two separate Python sessions
```

When it's green, ask for a Review. That's the end of P1.
