"""Try the finished toolkit: a terminal chat that streams its replies and saves itself.

    uv run python phases/00-python-for-ai/projects/01-chat-toolkit/demo.py [chat.jsonl]

Run it again with the same file and the conversation resumes. Needs all 5 Milestones done.
The replies come from `EchoClient`; Phase 5 swaps in a real model behind the same `LLMClient`.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # makes `chat_toolkit` importable

from chat_toolkit.chat import ChatSession, chat_stream  # noqa: E402
from chat_toolkit.client import EchoClient  # noqa: E402
from chat_toolkit.storage import save_conversation  # noqa: E402


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "chat.jsonl"
    session = ChatSession.resume(EchoClient(), path)
    print(f"{len(session.conversation)} messages loaded from {path}. Commands: /history, /quit")
    while True:
        try:
            text = input("you> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text == "/quit":
            break
        if text == "/history":
            for message in session.conversation.messages:
                print(f"{message.role.value:>11}: {message.content}")
            continue
        print("bot> ", end="", flush=True)
        for chunk in chat_stream(session.client, session.conversation, text):
            print(chunk, end="", flush=True)
            time.sleep(0.05)  # pretend the model needs time to generate each chunk
        save_conversation(session.conversation, session.path)  # chat_stream only updates memory
        print()


if __name__ == "__main__":
    main()
