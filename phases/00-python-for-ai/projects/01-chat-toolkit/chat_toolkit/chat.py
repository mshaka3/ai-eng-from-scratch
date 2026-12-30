"""M5: wiring it together into a chat loop over any client."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from os import PathLike

from chat_toolkit.client import LLMClient
from chat_toolkit.models import Conversation, Message, Role
from chat_toolkit.storage import load_conversation, save_conversation


def chat(client: LLMClient, conversation: Conversation, text: str) -> Message:
    if not isinstance(text, str):
        raise TypeError(f"expected text to be a str got:{text!r}")

    reply = client.complete([*conversation.messages, Message(Role.USER, text)])
    conversation.add(Role.USER, text)

    return conversation.add(Role.ASSISTANT, reply)


def chat_stream(client: LLMClient, conversation: Conversation, text: str) -> Iterator[str]:
    if not isinstance(text, str):
        raise TypeError(f"expected text to be a type str got: {text!r}")

    chunks = []
    for chunk in client.stream([*conversation.messages, Message(Role.USER, text)]):
        chunks.append(chunk)
        yield chunk

    conversation.add(Role.USER, text)
    conversation.add(Role.ASSISTANT, "".join(chunks))


@dataclass
class ChatSession:
    client: LLMClient
    path: str | PathLike[str]
    conversation: Conversation = field(default_factory=Conversation)

    def send(self, text: str) -> str:
        reply = chat(self.client, self.conversation, text)
        save_conversation(conversation=self.conversation, path=self.path)

        return reply.content

    @classmethod
    def resume(cls, client: LLMClient, path: str | PathLike[str]) -> ChatSession:
        try:
            conv = load_conversation(path)
        except FileNotFoundError:
            conv = Conversation([])

        return cls(client, path, conv)
