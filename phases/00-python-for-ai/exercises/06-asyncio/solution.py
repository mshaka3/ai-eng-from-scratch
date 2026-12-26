from __future__ import annotations

from collections.abc import AsyncIterable, AsyncIterator, Sequence
from typing import Protocol


class Client(Protocol):
    async def complete(self, prompt: str) -> str: ...


async def fetch_all(
    client: Client,
    prompts: Sequence[str],
    *,
    max_concurrency: int = 5,
    timeout: float | None = None,
) -> list[str | Exception]:
    raise NotImplementedError


async def with_fallback(primary: Client, fallback: Client, prompt: str, *, timeout: float) -> str:
    raise NotImplementedError


def abatched[T](source: AsyncIterable[T], n: int) -> AsyncIterator[list[T]]:
    raise NotImplementedError
