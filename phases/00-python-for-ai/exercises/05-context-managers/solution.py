from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from os import PathLike
from typing import Any


class Timer:
    def __init__(self, clock: Callable[[], float] = time.perf_counter) -> None:
        raise NotImplementedError

    # TODO: __enter__ and __exit__


@contextmanager
def temporary_attr(obj: Any, name: str, value: Any) -> Iterator[None]:
    raise NotImplementedError


def atomic_write(path: str | PathLike[str], mode: str = "w", encoding: str = "utf-8") -> Any:
    """Returns a context manager yielding a writable file object (IO[str] or IO[bytes])."""
    raise NotImplementedError

