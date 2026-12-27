"""M1: typed chat messages and conversations."""

from __future__ import annotations

from enum import StrEnum
from typing import Any


class Role(StrEnum):
    ...  # TODO (M1): members


class Message:  # TODO (M1): make this a frozen dataclass with fields `role` and `content`
    def __init__(self, role: Role, content: str) -> None:
        raise NotImplementedError


class Conversation:  # TODO (M1): make this a dataclass with a `messages` field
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
