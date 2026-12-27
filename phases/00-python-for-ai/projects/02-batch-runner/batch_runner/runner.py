"""Running many LLM calls concurrently (M3)."""

from __future__ import annotations

from collections.abc import AsyncIterable, AsyncIterator, Sequence
from typing import Protocol


class AsyncLLMClient(Protocol):
    """Anything with an async `complete` method is a client. No inheritance needed."""

    async def complete(self, prompt: str) -> str: ...


async def run_all(
    client: AsyncLLMClient,
    prompts: Sequence[str],
    *,
    max_concurrency: int = 5,
) -> list[str | Exception]:
    # TODO (M3)
    raise NotImplementedError


def abatched[T](source: AsyncIterable[T], n: int) -> AsyncIterator[list[T]]:
    # TODO (M3)
    raise NotImplementedError
