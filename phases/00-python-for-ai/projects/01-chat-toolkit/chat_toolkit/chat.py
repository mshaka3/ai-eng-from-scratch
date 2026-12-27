"""M5: wiring it together into a chat loop over any client."""

from __future__ import annotations

from collections.abc import Iterator
from os import PathLike

from chat_toolkit.client import LLMClient
from chat_toolkit.models import Conversation, Message


def chat(client: LLMClient, conversation: Conversation, text: str) -> Message:
    raise NotImplementedError  # TODO (M5)


def chat_stream(client: LLMClient, conversation: Conversation, text: str) -> Iterator[str]:
    raise NotImplementedError  # TODO (M5)


class ChatSession:  # TODO (M5): a dataclass with fields `client`, `path`, `conversation`
    def __init__(
        self,
        client: LLMClient,
        path: str | PathLike[str],
        conversation: Conversation | None = None,
    ) -> None:
        raise NotImplementedError

    def send(self, text: str) -> str:
        raise NotImplementedError

    @classmethod
    def resume(cls, client: LLMClient, path: str | PathLike[str]) -> ChatSession:
        raise NotImplementedError
