"""M4: timing, crash-safe writes, and saving conversations to disk."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from os import PathLike
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import IO, Any

from chat_toolkit.models import Conversation
from chat_toolkit.text import read_jsonl


class Timer:
    def __init__(self, clock: Callable[[], float] = time.perf_counter) -> None:
        self.clock = clock
        self.elapsed: float | None = None

    def __enter__(self) -> Timer:
        self.elapsed = None
        self._start = self.clock()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.elapsed = self.clock() - self._start


@contextmanager
def atomic_write(
    path: str | PathLike[str], mode: str = "w", encoding: str = "utf-8"
) -> Iterator[IO[Any]]:
    if mode not in ("w", "wb"):
        raise ValueError(f"Only w and wb modes are expected got: {mode!r}")

    tmp = NamedTemporaryFile(
        dir=Path(path).parent, mode=mode, encoding=(encoding if mode == "w" else None), delete=False
    )
    try:
        yield tmp
        tmp.close()
        os.replace(tmp.name, path)  # rename: from tmp, to path
    except BaseException:
        tmp.close()
        os.remove(tmp.name)
        raise


def save_conversation(conversation: Conversation, path: str | PathLike[str]) -> None:
    with atomic_write(path) as f:
        for message in conversation.to_api():
            f.write(json.dumps(message) + "\n")


def load_conversation(path: str | PathLike[str]) -> Conversation:
    lines = read_jsonl(path)
    c = Conversation.from_api(list(lines))
    return c
