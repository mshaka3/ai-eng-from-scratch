from __future__ import annotations

from enum import StrEnum
from typing import Any


class Role(StrEnum):
    ...  # TODO: members


class Message:  # TODO: make this a frozen dataclass with fields `role` and `content`
    def __init__(self, role: Role | str, content: str) -> None:
        raise NotImplementedError


class Conversation:  # TODO: make this a dataclass with a `messages` field
    def __init__(self, messages: list[Message] | None = None) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    def add(self, role: Role | str, content: str) -> Message:
        raise NotImplementedError

    def last(self, role: Role | str | None = None) -> Message | None:
        raise NotImplementedError

    def to_api(self) -> list[dict[str, str]]:
        raise NotImplementedError

    @classmethod
    def from_api(cls, data: list[dict[str, Any]]) -> Conversation:
        raise NotImplementedError
