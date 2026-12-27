"""M4: timing, crash-safe writes, and saving conversations to disk."""

from __future__ import annotations

import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from os import PathLike
from typing import IO, Any

from chat_toolkit.models import Conversation


class Timer:
    def __init__(self, clock: Callable[[], float] = time.perf_counter) -> None:
        raise NotImplementedError  # TODO (M4)

    # TODO (M4): __enter__ and __exit__


def atomic_write(
    path: str | PathLike[str], mode: str = "w", encoding: str = "utf-8"
) -> AbstractContextManager[IO[Any]]:
    raise NotImplementedError  # TODO (M4): a generator-based context manager


def save_conversation(conversation: Conversation, path: str | PathLike[str]) -> None:
    raise NotImplementedError  # TODO (M4)


def load_conversation(path: str | PathLike[str]) -> Conversation:
    raise NotImplementedError  # TODO (M4)

