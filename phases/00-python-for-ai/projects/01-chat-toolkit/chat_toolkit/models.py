"""M1: typed chat messages and conversations."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


def to_role(role: object) -> Role:
    if isinstance(role, Role):
        return role
    elif isinstance(role, str):
        return Role(role)
    else:
        raise TypeError(f"unknown type of role:{type(role)}")


class Role(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass(frozen=True)
class Message:
    role: Role
    content: str

    def __post_init__(self) -> None:
        if not isinstance(self.role, Role):
            raise TypeError(f"role must be a Role, got {type(self.role).__name__}")
        if not isinstance(self.content, str):
            raise TypeError(f"content must be a str, got {type(self.content).__name__}")


@dataclass
class Conversation:
    messages: list[Message] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.messages)

    def add(self, role: Role | str, content: str) -> Message:
        role = to_role(role)
        if Role.SYSTEM == role and self.messages:
            raise ValueError("SYSTEM message can only be the first msg.")

        msg = Message(role, content)
        self.messages.append(msg)
        return msg

    def last(self, role: Role | str | None = None) -> Message | None:
        if role is not None:
            role = to_role(role)
            for message in reversed(self.messages):
                if message.role == role:
                    return message
            return None

        return self.messages[-1] if self.messages else None

    def to_api(self) -> list[dict[str, str]]:
        api_response: list[dict[str, str]] = []
        for message in self.messages:
            api_response.append({"role": message.role.value, "content": message.content})

        return api_response

    @classmethod
    def from_api(cls, data: list[dict[str, Any]]) -> Conversation:
        c = cls()
        for message in data:
            if "role" not in message or "content" not in message:
                raise ValueError("missing key")

            c.add(message["role"], message["content"])
        return c
