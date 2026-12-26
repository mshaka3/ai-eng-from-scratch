from __future__ import annotations

from collections.abc import Iterable, Iterator
from os import PathLike
from typing import Any


def batched[T](iterable: Iterable[T], n: int) -> Iterator[list[T]]:
    raise NotImplementedError


def read_jsonl(path: str | PathLike[str]) -> Iterator[dict[str, Any]]:
    raise NotImplementedError


def chunk_text(text: str, size: int, overlap: int = 0) -> Iterator[str]:
    raise NotImplementedError
