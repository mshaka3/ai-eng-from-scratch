import dataclasses
import inspect
from collections.abc import Iterator

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chat_toolkit.chat import ChatSession, chat, chat_stream
from chat_toolkit.client import EchoClient, FakeClient, ScriptExhausted
from chat_toolkit.models import Conversation, Message, Role
from chat_toolkit.storage import load_conversation, save_conversation


class Boom(Exception):
    pass


class BrokenClient:
    """Streams `chunks`, then raises Boom. `complete` always raises."""

    def __init__(self, chunks=()):
        self.chunks = list(chunks)
        self.calls = 0

    def complete(self, messages):
        self.calls += 1
        raise Boom

    def stream(self, messages):
        self.calls += 1
        yield from self.chunks
        raise Boom


def started():
    c = Conversation()
    c.add(Role.SYSTEM, "be brief")
    c.add(Role.USER, "hi")
    c.add(Role.ASSISTANT, "hello")
    return c


# --- chat ---------------------------------------------------------------------------------

def test_chat_appends_user_and_assistant_and_returns_reply():
    c = started()
    reply = chat(FakeClient(["fine, thanks"]), c, "how are you?")
    assert reply == Message(Role.ASSISTANT, "fine, thanks")
    assert c.messages[-2:] == [Message(Role.USER, "how are you?"), reply]
    assert len(c) == 5


def test_chat_sends_history_plus_new_user_message():
    c = started()
    client = FakeClient(["ok"])
    chat(client, c, "next")
    assert client.calls == [tuple(started().messages) + (Message(Role.USER, "next"),)]


def test_chat_on_empty_conversation():
    c = Conversation()
    chat(EchoClient(), c, "ping")
    assert c.to_api() == [{"role": "user", "content": "ping"},
                          {"role": "assistant", "content": "You said: ping"}]


def test_chat_works_with_any_client():
    class Upper:
        def complete(self, messages):
            return messages[-1].content.upper()

        def stream(self, messages):
            return iter([self.complete(messages)])

    assert chat(Upper(), Conversation(), "abc").content == "ABC"


def test_chat_client_failure_leaves_conversation_unchanged():
    c = started()
    with pytest.raises(Boom):
        chat(BrokenClient(), c, "hi again")
    assert c == started()


def test_chat_script_exhausted_propagates_unchanged():
    c = started()
    with pytest.raises(ScriptExhausted):
        chat(FakeClient([]), c, "hi again")
    assert c == started()


def test_chat_invalid_text_does_not_call_client():
    c = started()
    client = BrokenClient()
    with pytest.raises(TypeError):
        chat(client, c, 42)  # type: ignore[arg-type]
    assert client.calls == 0
    assert c == started()


# --- chat_stream --------------------------------------------------------------------------

def test_chat_stream_yields_chunks_then_appends():
    c = started()
    out = chat_stream(FakeClient(["streamed reply"], chunk_size=4), c, "go")
    assert isinstance(out, Iterator)
    assert list(out) == ["stre", "amed", " rep", "ly"]
    assert c.messages[-2:] == [Message(Role.USER, "go"),
                               Message(Role.ASSISTANT, "streamed reply")]


def test_chat_stream_is_lazy():
    c = started()
    client = FakeClient(["abc"])
    out = chat_stream(client, c, "go")
    assert client.calls == []
    assert c == started()
    next(out)
    assert len(client.calls) == 1


def test_chat_stream_appends_only_after_last_chunk():
    c = started()
    out = chat_stream(FakeClient(["abcdef"], chunk_size=3), c, "go")
    assert next(out) == "abc"
    assert c == started()
    assert next(out) == "def"
    assert c == started()
    with pytest.raises(StopIteration):
        next(out)
    assert len(c) == 5


def test_chat_stream_sends_history_plus_user_message():
    c = started()
    client = FakeClient(["ok"])
    list(chat_stream(client, c, "next"))
    assert client.calls == [tuple(started().messages) + (Message(Role.USER, "next"),)]


def test_chat_stream_empty_reply():
    c = Conversation()
    assert list(chat_stream(FakeClient([""]), c, "hi")) == []
    assert c.last() == Message(Role.ASSISTANT, "")


def test_chat_stream_failure_midway_leaves_conversation_unchanged():
    c = started()
    out = chat_stream(BrokenClient(["par", "tial"]), c, "go")
    assert next(out) == "par"
    assert next(out) == "tial"
    with pytest.raises(Boom):
        next(out)
    assert c == started()


def test_chat_stream_abandoned_early_leaves_conversation_unchanged():
    c = started()
    out = chat_stream(FakeClient(["abcdef"], chunk_size=2), c, "go")
    assert next(out) == "ab"
    out.close()
    assert c == started()


def test_chat_stream_break_in_for_loop():
    c = started()
    for chunk in chat_stream(FakeClient(["abcdef"], chunk_size=2), c, "go"):
        assert chunk == "ab"
        break
    assert c == started()


@given(st.text(max_size=30), st.integers(1, 8))
def test_chat_stream_matches_chat_property(reply, size):
    a, b = Conversation(), Conversation()
    chunks = list(chat_stream(FakeClient([reply], chunk_size=size), a, "q"))
    chat(FakeClient([reply]), b, "q")
    assert "".join(chunks) == reply
    assert a == b


# --- ChatSession --------------------------------------------------------------------------

def test_session_is_dataclass():
    assert dataclasses.is_dataclass(ChatSession)
    assert [f.name for f in dataclasses.fields(ChatSession)] == ["client", "path", "conversation"]


def test_session_conversation_default_is_on_the_field():
    """The default belongs on the dataclass field, not in a hand-written __init__."""
    field = {f.name: f for f in dataclasses.fields(ChatSession)}["conversation"]
    assert field.default_factory is not dataclasses.MISSING
    assert field.default_factory() == Conversation()


def test_session_default_conversations_not_shared(tmp_path):
    a = ChatSession(EchoClient(), tmp_path / "a.jsonl")
    b = ChatSession(EchoClient(), tmp_path / "b.jsonl")
    assert a.conversation == Conversation()
    assert a.conversation is not b.conversation


def test_session_send_returns_text_and_saves(tmp_path):
    path = tmp_path / "chat.jsonl"
    s = ChatSession(FakeClient(["one", "two"]), path)
    assert s.send("a") == "one"
    assert load_conversation(path) == s.conversation
    assert s.send("b") == "two"
    assert load_conversation(path) == s.conversation
    assert len(s.conversation) == 4


def test_session_failed_send_keeps_file_and_conversation(tmp_path):
    path = tmp_path / "chat.jsonl"
    s = ChatSession(FakeClient(["one"]), path)
    s.send("a")
    before = path.read_text()
    with pytest.raises(ScriptExhausted):
        s.send("b")
    assert path.read_text() == before
    assert len(s.conversation) == 2


def test_session_resume_existing(tmp_path):
    path = tmp_path / "chat.jsonl"
    save_conversation(started(), path)
    client = FakeClient(["again"])
    s = ChatSession.resume(client, path)
    assert isinstance(s, ChatSession)
    assert s.client is client
    assert s.conversation == started()
    s.send("more")
    assert load_conversation(path).last() == Message(Role.ASSISTANT, "again")


def test_session_resume_missing_file_starts_empty(tmp_path):
    path = tmp_path / "new.jsonl"
    s = ChatSession.resume(EchoClient(), str(path))
    assert s.conversation == Conversation()
    assert not path.exists()
    s.send("hi")
    assert path.exists()


def test_session_resume_is_classmethod():
    assert isinstance(inspect.getattr_static(ChatSession, "resume"), classmethod)


def test_session_resume_corrupt_file_raises(tmp_path):
    path = tmp_path / "chat.jsonl"
    path.write_text("garbage\n")
    with pytest.raises(ValueError):
        ChatSession.resume(EchoClient(), path)
