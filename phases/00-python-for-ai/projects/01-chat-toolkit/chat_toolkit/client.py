"""M2: the interface every LLM client satisfies, and two clients for tests and demos."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence
from typing import Protocol

from chat_toolkit.models import Message


class LLMClient(Protocol):  # TODO (M2): make it runtime-checkable and declare its methods
    ...


class ScriptExhausted(Exception):
    """Raised by `FakeClient` when it has no replies left."""


class FakeClient:
    def __init__(self, replies: Iterable[str], chunk_size: int = 3) -> None:
        raise NotImplementedError  # TODO (M2)

    def complete(self, messages: Sequence[Message]) -> str:
        raise NotImplementedError  # TODO (M2)

    def stream(self, messages: Sequence[Message]) -> Iterator[str]:
        raise NotImplementedError  # TODO (M2)


class EchoClient:
    def complete(self, messages: Sequence[Message]) -> str:
        raise NotImplementedError  # TODO (M2)

    def stream(self, messages: Sequence[Message]) -> Iterator[str]:
        raise NotImplementedError  # TODO (M2)
