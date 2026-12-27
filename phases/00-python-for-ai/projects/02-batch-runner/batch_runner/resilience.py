"""Timeouts, fallbacks and a usage report for a whole batch (M4)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from batch_runner.runner import AsyncLLMClient


@dataclass
class Result:
    """The outcome for one prompt: either `text` or `error` is set, never both."""

    prompt: str
    text: str | None = None
    error: Exception | None = None
    used_fallback: bool = False

    @property
    def ok(self) -> bool:
        # TODO (M4)
        raise NotImplementedError


@dataclass
class Usage:
    """Counters for one batch."""

    calls: int = 0
    timeouts: int = 0
    fallbacks: int = 0
    failures: int = 0


async def with_fallback(
    primary: AsyncLLMClient,
    fallback: AsyncLLMClient,
    prompt: str,
    *,
    timeout: float | None = None,
) -> str:
    # TODO (M4)
    raise NotImplementedError


async def run_batch(
    primary: AsyncLLMClient,
    prompts: Sequence[str],
    *,
    fallback: AsyncLLMClient | None = None,
    timeout: float | None = None,
    max_concurrency: int = 5,
) -> tuple[list[Result], Usage]:
    # TODO (M4)
    raise NotImplementedError
