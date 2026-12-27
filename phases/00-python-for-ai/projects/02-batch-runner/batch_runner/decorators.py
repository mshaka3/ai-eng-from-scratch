"""Decorators that wrap any function: counting, caching (M1) and retrying (M2)."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Protocol


class Counted(Protocol):
    """What `count_calls` returns: callable like the original, plus a `calls` counter."""

    calls: int

    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...


class Memoized(Protocol):
    """What `memoize` returns: callable like the original, plus cache statistics."""

    hits: int
    misses: int
    cache_clear: Callable[[], None]

    def __call__(self, *args: Any, **kwargs: Any) -> Any: ...


def count_calls(func: Callable[..., Any]) -> Counted:
    # TODO (M1)
    raise NotImplementedError


def memoize(func: Callable[..., Any]) -> Memoized:
    # TODO (M1)
    raise NotImplementedError


def retry(
    times: int = 3,
    *,
    exceptions: type[BaseException] | tuple[type[BaseException], ...] = (Exception,),
    base_delay: float = 0.1,
    backoff: float = 2.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    # TODO (M2)
    raise NotImplementedError
