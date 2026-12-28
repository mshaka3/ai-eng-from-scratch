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
        if len(self.replies) == 0:
            raise ScriptExhausted

        self.calls.append(tuple(messages))

        reply = self.replies.pop(0)
        chunks: list[str] = []
        for i in range(0, len(reply), self.chunk_size):
            chunks.append(reply[i : i + self.chunk_size])

        return iter(chunks)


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
        chunks: list[str] | None = None

        for message in messages:
            if message.role == "user":
                msg = message.content
                chunks = []
                for i in range(0, len(msg), 2):
                    chunks.append(msg[i : i + 2])
        if chunks is None:
            raise ValueError("no messages with user role found")

        return iter(f"You said: {''.join(chunks)}")
