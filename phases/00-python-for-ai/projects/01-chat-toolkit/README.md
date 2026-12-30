# P1 · Chat toolkit

Every LLM application, whether it's a chatbot, an agent or a RAG pipeline, has the same layer at the bottom. It holds typed chat messages and a client interface that any model provider can plug into. It also streams replies as they arrive and saves conversations so a crash can't corrupt them. In this Project you build that layer from scratch, one Milestone at a time. By the end it is a small working chat library: `ChatSession(client, "chat.jsonl").send("hi")`.

## Milestones

Work in order. Each Milestone has a lesson and Instructions in `milestones/`, and Hints in a separate file next to it.

| # | Milestone | You learn | You build |
|---|---|---|---|
| M1 | [Classes and dataclasses](milestones/m1-classes.md) | classes, `self`, dunder methods, dataclasses, enums, classmethods | `Role`, `Message`, `Conversation` in `models.py` |
| M2 | [Protocols](milestones/m2-protocols.md) | structural typing, `Protocol`, custom exceptions, iterators | `LLMClient`, `FakeClient`, `EchoClient` in `client.py` |
| M3 | [Generators](milestones/m3-generators.md) | iterators, `yield`, laziness, `itertools` | `batched`, `read_jsonl`, `chunk_text` in `text.py` |
| M4 | [Context managers](milestones/m4-context-managers.md) | `with`, `__enter__`/`__exit__`, `@contextmanager`, atomic writes | `Timer`, `atomic_write`, `save_conversation`, `load_conversation` in `storage.py` |
| M5 | [Chat loop](milestones/m5-chat.md) | putting it together; generator cleanup; all-or-nothing updates | `chat`, `chat_stream`, `ChatSession` in `chat.py` |

## Layout

```
chat_toolkit/        # your code: one module per Milestone, starters raise NotImplementedError
  models.py  client.py  text.py  storage.py  chat.py
milestones/          # m<N>-<topic>.md (lesson + Instructions) and m<N>-hints.md
tests/               # test_m<N>_*.py, one file per Milestone
REVIEWS.md           # findings from each Review
```

Later modules import earlier ones (`chat.py` uses everything), so the earlier tests must keep passing as you go.

## Run

```sh
# one Milestone
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m1_models.py
# the whole Project
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit
# what the Review runs, besides the tests
uv run ruff check phases/00-python-for-ai/projects/01-chat-toolkit
uv run pyright phases/00-python-for-ai/projects/01-chat-toolkit/chat_toolkit
```

When all five Milestones pass, try the result: `uv run python phases/00-python-for-ai/projects/01-chat-toolkit/demo.py` opens a chat in the terminal that streams its replies and saves itself to `chat.jsonl` (run it again to resume).

When a Milestone's tests pass, ask for a Review ("review P1 M1") before you start the next one.
