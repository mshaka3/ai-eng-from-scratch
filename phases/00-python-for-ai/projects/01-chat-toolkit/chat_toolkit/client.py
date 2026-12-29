"""M2: the interface every LLM client satisfies, and two clients for tests and demos."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from typing import Protocol, runtime_checkable

from chat_toolkit.models import Message


@runtime_checkable
class LLMClient(Protocol):
    def complete(self, messages: Sequence[Message]) -> str: ...
    def stream(self, messages: Sequence[Message]) -> Iterator[str]: ...


class ScriptExhausted(Exception):
    """Raised by `FakeClient` when it has no replies left."""


class FakeClient:
    def __init__(self, replies: Iterable[str], chunk_size: int = 3) -> None:
        if chunk_size < 1:
            raise ValueError("chunk_size < 1")

        self.replies = list(replies)
        self.chunk_size = chunk_size
        self.calls: list[tuple[Message, ...]] = []

    def complete(self, messages: Sequence[Message]) -> str:
        if len(self.replies) == 0:
            raise ScriptExhausted

        self.calls.append(tuple(messages))

        return f"{self.replies.pop(0)}"

    def stream(self, messages: Sequence[Message]) -> Iterator[str]:
        reply = self.complete(messages)
        for i in range(0, len(reply), self.chunk_size):
            yield reply[i : i + self.chunk_size]


class EchoClient:
    def complete(self, messages: Sequence[Message]) -> str:
        msg = None
        for message in messages:
            if message.role == "user":
                msg = message.content
        if msg is None:
            raise ValueError("no messages with user role found")
        return f"You said: {msg}"

    def stream(self, messages: Sequence[Message]) -> Iterator[str]:
        reply = self.complete(messages)
        for i in range(0, len(reply), 2):
            yield reply[i : i + 2]
