# 01 · Typed models

Every LLM application passes chat messages around. Model them as typed, validated values.

## Concept

- **Enums** (`enum.Enum`, `enum.StrEnum`) define a closed set of named values. A `StrEnum` member is also a `str`.
- **Dataclasses** (`@dataclasses.dataclass`) generate `__init__`, `__repr__` and `__eq__` from annotated class fields. Python's closest equivalent to a TypeScript `interface` plus a constructor.
- `frozen=True` makes instances immutable and hashable. `__post_init__` runs right after the generated `__init__`, which is where validation goes.
- A **classmethod** receives the class instead of an instance; it is the idiomatic way to write alternative constructors such as `from_api`.

Read: Python docs for [`dataclasses`](https://docs.python.org/3/library/dataclasses.html) and [`enum`](https://docs.python.org/3/library/enum.html).

## Instructions

Implement in `solution.py`:

### `Role`
A `StrEnum` with exactly these members: `SYSTEM = "system"`, `USER = "user"`, `ASSISTANT = "assistant"`.

### `Message`
A **frozen dataclass** with fields, in this order: `role: Role`, `content: str`.

- `role` may be passed as a `Role` or as a plain string equal to a member's value (`"user"`). Either way, after construction `message.role` is a `Role` member.
- An unknown role string raises `ValueError`. A role that is neither a `Role` nor a `str` raises `TypeError`.
- `content` that is not a `str` raises `TypeError`. Empty string content is allowed.
- Two messages with the same role and content are equal and have the same hash.
- Assigning to a field after construction raises `dataclasses.FrozenInstanceError`.

### `Conversation`
A (non-frozen) **dataclass** with one field: `messages: list[Message]`, defaulting to a new empty list for every instance.

- `len(conversation)` is the number of messages.
- `add(role, content) -> Message` creates a `Message` (same validation rules), appends it and returns it.
  - A `SYSTEM` message may only be the first message. Adding one to a non-empty conversation raises `ValueError` and leaves the conversation unchanged.
- `last(role=None) -> Message | None` returns the most recent message, or the most recent message with that role (a `Role` or a role string) when given. Returns `None` if there is none.
- `to_api() -> list[dict[str, str]]` returns `[{"role": "user", "content": "hi"}, ...]` in order. Role values are plain `str` with `type(...) is str`, not `Role` members.
- `Conversation.from_api(data)` is a **classmethod** that builds a conversation from that same list-of-dicts shape, applying all the rules above (including the system-message rule). A dict missing `"role"` or `"content"` raises `ValueError`. Extra keys are ignored.

`Conversation.from_api(c.to_api()) == c` must hold for every valid conversation `c`.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/01-typed-models
```
