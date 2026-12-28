from collections.abc import Iterator

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chat_toolkit.client import EchoClient, FakeClient, LLMClient, ScriptExhausted
from chat_toolkit.models import Message, Role


def msgs(*pairs):
    return [Message(Role(r), c) for r, c in pairs]


def hi():
    return msgs(("user", "hi"))

# --- the Protocol -------------------------------------------------------------------------

def test_llmclient_is_protocol_with_methods():
    assert getattr(LLMClient, "_is_protocol", False)
    assert callable(getattr(LLMClient, "complete", None))
    assert callable(getattr(LLMClient, "stream", None))


def test_runtime_checkable_structural():
    class Duck:
        def complete(self, messages):
            return ""

        def stream(self, messages):
            return iter([])

    class OnlyComplete:
        def complete(self, messages):
            return ""

    assert isinstance(Duck(), LLMClient)
    assert not isinstance(OnlyComplete(), LLMClient)
    assert not isinstance("text", LLMClient)


@pytest.mark.parametrize("cls", [FakeClient, EchoClient])
def test_clients_do_not_inherit_protocol(cls):
    assert LLMClient not in cls.__mro__


def test_clients_satisfy_protocol():
    assert isinstance(FakeClient([]), LLMClient)
    assert isinstance(EchoClient(), LLMClient)


# --- FakeClient.complete ------------------------------------------------------------------

def test_fake_complete_returns_replies_in_order():
    client = FakeClient(["one", "two"])
    assert client.complete(hi()) == "one"
    assert client.complete(hi()) == "two"


def test_fake_raises_script_exhausted():
    client = FakeClient(["only"])
    client.complete(hi())
    with pytest.raises(ScriptExhausted):
        client.complete(hi())


def test_fake_empty_script():
    with pytest.raises(ScriptExhausted):
        FakeClient([]).complete(hi())


def test_script_exhausted_is_an_exception_not_runtime_error():
    assert issubclass(ScriptExhausted, Exception)
    assert not issubclass(ScriptExhausted, RuntimeError)


def test_fake_records_calls():
    client = FakeClient(["a", "b"])
    first = msgs(("user", "hi"))
    second = msgs(("user", "hi"), ("assistant", "a"), ("user", "more"))
    client.complete(first)
    client.complete(second)
    assert client.calls == [tuple(first), tuple(second)]
    assert all(type(call) is tuple for call in client.calls)


def test_fake_call_record_is_a_snapshot():
    client = FakeClient(["a"])
    history = msgs(("user", "hi"))
    client.complete(history)
    history.append(Message(Role.ASSISTANT, "a"))
    assert client.calls == [(Message(Role.USER, "hi"),)]


def test_fake_failed_call_not_recorded():
    client = FakeClient([])
    with pytest.raises(ScriptExhausted):
        client.complete(hi())
    assert client.calls == []


def test_fake_accepts_any_iterable_and_copies_it():
    replies = ["a", "b"]
    client = FakeClient(replies)
    replies.clear()
    assert client.complete(hi()) == "a"
    assert FakeClient(r for r in ["x"]).complete(hi()) == "x"


def test_fake_instances_independent():
    a, b = FakeClient(["a"]), FakeClient(["b"])
    assert a.complete(hi()) == "a"
    assert b.complete(hi()) == "b"
    assert len(a.calls) == len(b.calls) == 1


# --- FakeClient.stream --------------------------------------------------------------------

def test_fake_stream_chunks():
    client = FakeClient(["abcdefgh"], chunk_size=3)
    out = client.stream(hi())
    assert isinstance(out, Iterator)
    assert list(out) == ["abc", "def", "gh"]


def test_fake_stream_default_chunk_size_is_3():
    assert list(FakeClient(["abcd"]).stream(hi())) == ["abc", "d"]


def test_fake_stream_empty_reply_yields_nothing():
    assert list(FakeClient([""]).stream(hi())) == []


def test_fake_stream_and_complete_share_one_script():
    client = FakeClient(["first", "second"], chunk_size=10)
    assert list(client.stream(hi())) == ["first"]
    assert client.complete(hi()) == "second"
    assert client.calls == [tuple(hi()), tuple(hi())]


def test_fake_stream_exhausted():
    client = FakeClient([])
    with pytest.raises(ScriptExhausted):
        list(client.stream(hi()))


@pytest.mark.parametrize("size", [0, -1])
def test_fake_invalid_chunk_size(size):
    with pytest.raises(ValueError):
        FakeClient(["x"], chunk_size=size)


@given(st.text(max_size=40), st.integers(1, 10))
def test_fake_stream_property(reply, size):
    chunks = list(FakeClient([reply], chunk_size=size).stream(hi()))
    assert "".join(chunks) == reply
    assert all(len(c) == size for c in chunks[:-1])
    assert all(1 <= len(c) <= size for c in chunks)


# --- EchoClient ---------------------------------------------------------------------------

def test_echo_complete():
    assert EchoClient().complete(hi()) == "You said: hi"


def test_echo_uses_last_user_message():
    history = msgs(("system", "s"), ("user", "first"), ("assistant", "a"), ("user", "second"),
                   ("assistant", "b"))
    assert EchoClient().complete(history) == "You said: second"


def test_echo_without_user_message():
    with pytest.raises(ValueError):
        EchoClient().complete(msgs(("system", "s")))
    with pytest.raises(ValueError):
        EchoClient().complete([])


def test_echo_stream_joins_to_complete():
    history = msgs(("user", "hello there"))
    out = EchoClient().stream(history)
    assert isinstance(out, Iterator)
    assert "".join(out) == EchoClient().complete(history)


def test_echo_user_message_with_empty_content():
    assert EchoClient().complete(msgs(("user", ""))) == "You said: "


def test_echo_stream_matches_complete_with_several_user_messages():
    history = msgs(("user", "first"), ("assistant", "a"), ("user", "second"))
    assert "".join(EchoClient().stream(history)) == "You said: second"


def test_echo_stream_without_user_message():
    with pytest.raises(ValueError):
        list(EchoClient().stream(msgs(("system", "s"))))


@given(st.lists(st.tuples(st.sampled_from(["system", "user", "assistant"]), st.text(max_size=8)),
                min_size=1, max_size=6).filter(lambda pairs: any(r == "user" for r, _ in pairs)))
def test_echo_stream_always_joins_to_complete(pairs):
    history = msgs(*pairs)
    assert "".join(EchoClient().stream(history)) == EchoClient().complete(history)


def test_echo_accepts_tuple():
    assert EchoClient().complete(tuple(hi())) == "You said: hi"
