from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol


class Tokenizer(Protocol):  # TODO: make it runtime-checkable and declare its methods
    ...


class CharTokenizer:
    def __init__(self, vocab: str) -> None:
        raise NotImplementedError

    @property
    def vocab_size(self) -> int:
        raise NotImplementedError

    def encode(self, text: str) -> list[int]:
        raise NotImplementedError

    def decode(self, ids: list[int]) -> str:
        raise NotImplementedError


class WordTokenizer:
    @classmethod
    def from_corpus(cls, texts: Iterable[str]) -> WordTokenizer:
        raise NotImplementedError

    @property
    def vocab_size(self) -> int:
        raise NotImplementedError

    def encode(self, text: str) -> list[int]:
        raise NotImplementedError

    def decode(self, ids: list[int]) -> str:
        raise NotImplementedError


def count_tokens(texts: Iterable[str], tokenizer: Tokenizer) -> int:
    raise NotImplementedError


def longest(texts: Iterable[str], tokenizer: Tokenizer) -> str | None:
    raise NotImplementedError
