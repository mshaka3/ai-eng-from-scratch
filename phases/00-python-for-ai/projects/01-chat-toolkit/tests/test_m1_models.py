import dataclasses

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chat_toolkit.models import Conversation, Message, Role

# --- Role ---------------------------------------------------------------------------------

def test_role_members():
    assert {r.name: r.value for r in Role} == {
        "SYSTEM": "system", "USER": "user", "ASSISTANT": "assistant"}


def test_role_members_are_strings():
    assert isinstance(Role.USER, str)
    assert Role.USER == "user"


def test_role_lookup_by_value():
    assert Role("assistant") is Role.ASSISTANT


# --- Message: shape -----------------------------------------------------------------------

def test_message_is_frozen_dataclass():
    assert dataclasses.is_dataclass(Message)
    assert [f.name for f in dataclasses.fields(Message)] == ["role", "content"]
    m = Message(Role.USER, "hi")
    with pytest.raises(dataclasses.FrozenInstanceError):
        m.content = "changed"  # type: ignore[misc]
    with pytest.raises(dataclasses.FrozenInstanceError):
        m.role = Role.ASSISTANT  # type: ignore[misc]


def test_message_keyword_construction():
    m = Message(content="hi", role=Role.ASSISTANT)
    assert m.role is Role.ASSISTANT
    assert m.content == "hi"


def test_message_repr_shows_fields():
    r = repr(Message(Role.USER, "hi"))
    assert r.startswith("Message(") and "'hi'" in r


# --- Message: validation ------------------------------------------------------------------

@pytest.mark.parametrize("role", ["user", "assistant", None, 1, ["user"], b"user"])
def test_message_role_must_be_a_role_member(role):
    with pytest.raises(TypeError):
        Message(role, "x")


@pytest.mark.parametrize("content", [None, 42, b"bytes", ["a"], {"text": "a"}])
def test_message_content_wrong_type(content):
    with pytest.raises(TypeError):
        Message(Role.USER, content)


def test_message_empty_content_allowed():
    assert Message(Role.USER, "").content == ""


# --- Message: equality and hashing --------------------------------------------------------

def test_message_equality_by_value():
    assert Message(Role.USER, "hi") == Message(Role.USER, "hi")
    assert Message(Role.USER, "hi") != Message(Role.ASSISTANT, "hi")
    assert Message(Role.USER, "hi") != Message(Role.USER, "hi!")


def test_message_hashable():
    a, b = Message(Role.USER, "hi"), Message(Role.USER, "hi")
    assert hash(a) == hash(b)
    assert len({a, b, Message(Role.ASSISTANT, "hi")}) == 2


# --- Conversation: shape and defaults -----------------------------------------------------

def test_conversation_is_dataclass_with_messages_field():
    assert dataclasses.is_dataclass(Conversation)
    assert [f.name for f in dataclasses.fields(Conversation)] == ["messages"]


def test_conversation_is_not_frozen():
    c = Conversation()
    c.messages = [Message(Role.USER, "hi")]
    assert len(c) == 1


def test_conversation_starts_empty():
    c = Conversation()
    assert c.messages == []
    assert len(c) == 0


def test_conversation_from_existing_list():
    msgs = [Message(Role.USER, "hi")]
    assert Conversation(msgs).messages == msgs


def test_default_messages_not_shared_between_instances():
    a, b = Conversation(), Conversation()
    a.add(Role.USER, "hi")
    assert len(a) == 1
    assert len(b) == 0
    assert a.messages is not b.messages


def test_conversation_equality():
    a, b = Conversation(), Conversation()
    a.add("user", "hi")
    b.add(Role.USER, "hi")
    assert a == b
    b.add("assistant", "hello")
    assert a != b


# --- Conversation.add ---------------------------------------------------------------------

def test_add_returns_and_appends_message():
    c = Conversation()
    m = c.add(Role.USER, "hi")
    assert m == Message(Role.USER, "hi")
    assert c.messages == [m]
    assert len(c) == 1


@pytest.mark.parametrize("raw, expected", [
    ("system", "SYSTEM"), ("user", "USER"), ("assistant", "ASSISTANT")])
def test_add_converts_role_strings(raw, expected):
    m = Conversation().add(raw, "x")
    assert m.role is Role[expected]


@pytest.mark.parametrize("raw", ["USER", "tool", "", " user", "users"])
def test_add_unknown_role_string(raw):
    c = Conversation()
    with pytest.raises(ValueError):
        c.add(raw, "x")
    assert len(c) == 0


@pytest.mark.parametrize("raw", [None, 1, 1.5, ["user"], b"user"])
def test_add_role_wrong_type(raw):
    c = Conversation()
    with pytest.raises(TypeError):
        c.add(raw, "x")
    assert len(c) == 0


def test_add_content_wrong_type():
    c = Conversation()
    with pytest.raises(TypeError):
        c.add("user", 3)  # type: ignore[arg-type]
    assert len(c) == 0


def test_system_message_allowed_first():
    c = Conversation()
    c.add(Role.SYSTEM, "be brief")
    c.add(Role.USER, "hi")
    assert [m.role for m in c.messages] == [Role.SYSTEM, Role.USER]


@pytest.mark.parametrize("as_member", [True, False])
def test_system_message_rejected_later(as_member):
    system = Role.SYSTEM if as_member else "system"
    c = Conversation()
    c.add(Role.USER, "hi")
    with pytest.raises(ValueError):
        c.add(system, "be brief")
    assert len(c) == 1


def test_second_system_message_rejected():
    c = Conversation()
    c.add(Role.SYSTEM, "a")
    with pytest.raises(ValueError):
        c.add(Role.SYSTEM, "b")
    assert len(c) == 1


# --- Conversation.last --------------------------------------------------------------------

def test_last_empty():
    assert Conversation().last() is None
    assert Conversation().last(Role.USER) is None


def test_last_any_and_by_role():
    c = Conversation()
    c.add("system", "s")
    u1 = c.add("user", "u1")
    a1 = c.add("assistant", "a1")
    u2 = c.add("user", "u2")
    assert c.last() == u2
    assert c.last(Role.USER) == u2
    assert c.last("assistant") == a1
    assert c.last(Role.SYSTEM) == Message(Role.SYSTEM, "s")
    assert u1 != u2


def test_last_returns_most_recent_of_equal_messages():
    c = Conversation()
    first = c.add("user", "same")
    c.add("assistant", "x")
    second = c.add("user", "same")
    assert c.last("user") is second
    assert c.last("user") is not first


def test_last_role_missing():
    c = Conversation()
    c.add("user", "hi")
    assert c.last(Role.ASSISTANT) is None


def test_last_unknown_role_string():
    c = Conversation()
    c.add("user", "hi")
    with pytest.raises(ValueError):
        c.last("robot")


def test_last_role_wrong_type():
    c = Conversation()
    c.add("user", "hi")
    with pytest.raises(TypeError):
        c.last(5)  # type: ignore[arg-type]


# --- to_api / from_api --------------------------------------------------------------------

def test_to_api():
    c = Conversation()
    c.add("system", "s")
    c.add("user", "hi")
    out = c.to_api()
    assert out == [{"role": "system", "content": "s"}, {"role": "user", "content": "hi"}]
    for d in out:
        assert type(d["role"]) is str
        assert set(d) == {"role", "content"}


def test_to_api_empty():
    assert Conversation().to_api() == []


def test_from_api_is_classmethod_and_builds():
    c = Conversation.from_api([{"role": "user", "content": "hi"},
                               {"role": "assistant", "content": "yo", "extra": 1}])
    assert isinstance(c, Conversation)
    assert c.messages == [Message(Role.USER, "hi"), Message(Role.ASSISTANT, "yo")]


def test_from_api_empty():
    assert Conversation.from_api([]) == Conversation()


@pytest.mark.parametrize("item", [{"role": "user"}, {"content": "hi"}, {}])
def test_from_api_missing_keys(item):
    with pytest.raises(ValueError):
        Conversation.from_api([item])


def test_from_api_applies_validation():
    with pytest.raises(ValueError):
        Conversation.from_api([{"role": "robot", "content": "x"}])
    with pytest.raises(TypeError):
        Conversation.from_api([{"role": "user", "content": 5}])
    # Present but the wrong type is a TypeError, as in `add`; only a missing key is a ValueError.
    with pytest.raises(TypeError):
        Conversation.from_api([{"role": 1, "content": "x"}])
    with pytest.raises(TypeError):
        Conversation.from_api([{"role": "user", "content": None}])
    with pytest.raises(ValueError):
        Conversation.from_api([{"role": "user", "content": "a"},
                               {"role": "system", "content": "b"}])


roles = st.sampled_from(["user", "assistant"])
conversations = st.tuples(
    st.one_of(st.none(), st.text()),
    st.lists(st.tuples(roles, st.text()), max_size=8),
)


@given(conversations)
def test_roundtrip_property(spec):
    system, rest = spec
    c = Conversation()
    if system is not None:
        c.add("system", system)
    for role, content in rest:
        c.add(role, content)
    assert Conversation.from_api(c.to_api()) == c
    assert len(c.to_api()) == len(c)
