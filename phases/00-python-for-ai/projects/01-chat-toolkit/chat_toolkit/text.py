"""M3: lazy helpers for batching, reading JSON Lines and chunking text."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator
from os import PathLike
from typing import Any


def _generate_items[T](iterable: Iterable[T], n: int) -> Iterator[list[T]]:
    items = []
    for item in iterable:
        items.append(item)
        if len(items) == n:
            yield items
            items = []

    if items:
        yield items


def batched[T](iterable: Iterable[T], n: int) -> Iterator[list[T]]:
    if n < 1:
        raise ValueError("bad n value expected n >= 1")

    return _generate_items(iterable, n)


def read_jsonl(path: str | PathLike[str]) -> Iterator[dict[str, Any]]:
    with open(path, encoding="UTF-8") as f:
        for line_number, line in enumerate(f, start=1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as err:
                raise ValueError(f"line {line_number}: not a valid JSON") from err

            if not isinstance(obj, dict):
                raise ValueError(f"line {line_number}: not a valid JSON")
            yield obj


def _chunk_it(text: str, size: int, overlap: int) -> Iterator[str]:
    step = size - overlap
    for i in range(0, len(text), step):
        yield text[i : i + size]
        if i + size >= len(text):
            break


def chunk_text(text: str, size: int, overlap: int = 0) -> Iterator[str]:
    if size < 1 or overlap < 0 or overlap >= size:
        raise ValueError("error in input values")

    return _chunk_it(text, size, overlap)
