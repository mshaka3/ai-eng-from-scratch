import inspect
import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

import chat_toolkit.storage as storage
from chat_toolkit.models import Conversation, Role
from chat_toolkit.storage import Timer, atomic_write, load_conversation, save_conversation


class FakeClock:
    def __init__(self, *times):
        self.times = list(times)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return self.times.pop(0)


# --- Timer --------------------------------------------------------------------------------

def test_timer_is_class_based():
    assert "__enter__" in vars(Timer) and "__exit__" in vars(Timer)


def test_timer_measures_with_fake_clock():
    clock = FakeClock(10.0, 12.5)
    t = Timer(clock=clock)
    assert t.elapsed is None
    with t as bound:
        assert bound is t
        assert t.elapsed is None
    assert t.elapsed == pytest.approx(2.5)
    assert clock.calls == 2


def test_timer_records_on_exception_and_propagates():
    t = Timer(clock=FakeClock(1.0, 4.0))
    with pytest.raises(ZeroDivisionError):
        with t:
            _ = 1 / 0
    assert t.elapsed == pytest.approx(3.0)


def test_timer_does_not_suppress_custom_exception():
    class Boom(Exception):
        pass

    err = Boom()
    with pytest.raises(Boom) as info:
        with Timer(clock=FakeClock(0.0, 1.0)):
            raise err
    assert info.value is err


def test_timer_reusable_resets():
    clock = FakeClock(0.0, 1.0, 5.0, 8.0)
    t = Timer(clock=clock)
    with t:
        pass
    assert t.elapsed == pytest.approx(1.0)
    with t:
        assert t.elapsed is None
    assert t.elapsed == pytest.approx(3.0)
    assert clock.calls == 4


def test_timer_default_clock_real_time():
    import time

    with Timer() as t:
        time.sleep(0.01)
    assert 0.005 < t.elapsed < 1.0


def test_timer_returns_falsy_from_exit():
    t = Timer(clock=FakeClock(0.0, 1.0))
    t.__enter__()
    assert not t.__exit__(ValueError, ValueError("x"), None)


# --- atomic_write -------------------------------------------------------------------------

def listing(d: Path):
    return sorted(p.name for p in d.iterdir())


def test_atomic_write_creates_file(tmp_path):
    target = tmp_path / "out.txt"
    with atomic_write(target) as f:
        f.write("hello ")
        f.write("wörld")
    assert target.read_text(encoding="utf-8") == "hello wörld"
    assert listing(tmp_path) == ["out.txt"]


def test_atomic_write_accepts_str_path(tmp_path):
    target = tmp_path / "out.txt"
    with atomic_write(str(target)) as f:
        f.write("x")
    assert target.read_text() == "x"


def test_atomic_write_replaces_existing(tmp_path):
    target = tmp_path / "out.txt"
    target.write_text("old")
    with atomic_write(target) as f:
        f.write("new")
    assert target.read_text() == "new"
    assert listing(tmp_path) == ["out.txt"]


def test_atomic_write_target_untouched_during_block(tmp_path):
    target = tmp_path / "out.txt"
    target.write_text("old")
    with atomic_write(target) as f:
        f.write("new")
        f.flush()
        assert target.read_text() == "old"


def test_atomic_write_new_target_absent_during_block(tmp_path):
    target = tmp_path / "out.txt"
    with atomic_write(target) as f:
        f.write("new")
        f.flush()
        assert not target.exists()
    assert target.exists()


def test_atomic_write_temp_file_in_same_directory(tmp_path):
    target = tmp_path / "out.txt"
    with atomic_write(target) as f:
        f.write("x")
        f.flush()
        extra = [n for n in listing(tmp_path) if n != "out.txt"]
        assert len(extra) == 1, "the temp file should live next to the target"


def test_atomic_write_exception_keeps_old_and_cleans_up(tmp_path):
    target = tmp_path / "out.txt"
    target.write_text("old")
    with pytest.raises(RuntimeError, match="crash"):
        with atomic_write(target) as f:
            f.write("half-writ")
            raise RuntimeError("crash")
    assert target.read_text() == "old"
    assert listing(tmp_path) == ["out.txt"]


def test_atomic_write_exception_new_file_never_appears(tmp_path):
    target = tmp_path / "out.txt"
    with pytest.raises(ValueError):
        with atomic_write(target) as f:
            f.write("x")
            raise ValueError
    assert listing(tmp_path) == []


def test_atomic_write_failed_replace_leaves_no_temp_file(tmp_path):
    target = tmp_path / "out"
    target.mkdir()  # a file can't replace a directory, so the final rename fails
    with pytest.raises(OSError):
        with atomic_write(target) as f:
            f.write("x")
    assert listing(tmp_path) == ["out"]


def test_atomic_write_binary(tmp_path):
    target = tmp_path / "weights.bin"
    with atomic_write(target, mode="wb") as f:
        f.write(b"\x00\x01\xff")
    assert target.read_bytes() == b"\x00\x01\xff"


def test_atomic_write_encoding(tmp_path):
    target = tmp_path / "latin.txt"
    with atomic_write(target, encoding="latin-1") as f:
        f.write("é")
    assert target.read_bytes() == b"\xe9"


@pytest.mark.parametrize("mode", ["a", "r", "w+", "x", "ab", ""])
def test_atomic_write_invalid_mode(tmp_path, mode):
    with pytest.raises(ValueError):
        with atomic_write(tmp_path / "out.txt", mode=mode) as f:
            f.write("x")
    assert listing(tmp_path) == []


def test_atomic_write_is_generator_based():
    assert inspect.isgeneratorfunction(getattr(atomic_write, "__wrapped__", None))


def test_atomic_write_file_closed_after(tmp_path):
    with atomic_write(tmp_path / "out.txt") as f:
        f.write("x")
    assert f.closed


@given(st.text(max_size=200))
def test_atomic_write_roundtrip_property(tmp_path_factory, text):
    d = tmp_path_factory.mktemp("aw")
    target = d / "t.txt"
    with atomic_write(target) as f:
        f.write(text)
    with open(target, encoding="utf-8", newline="") as fh:
        assert fh.read() == text
    assert listing(d) == ["t.txt"]


# --- save_conversation / load_conversation ------------------------------------------------

def sample_conversation():
    c = Conversation()
    c.add(Role.SYSTEM, "be brief")
    c.add(Role.USER, "héllo 🙂\nsecond line")
    c.add(Role.ASSISTANT, 'quotes " and \\ backslash')
    return c


def test_save_writes_one_json_object_per_line(tmp_path):
    target = tmp_path / "chat.jsonl"
    save_conversation(sample_conversation(), target)
    lines = target.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == sample_conversation().to_api()


def test_save_file_ends_with_newline(tmp_path):
    target = tmp_path / "chat.jsonl"
    save_conversation(sample_conversation(), target)
    assert target.read_text(encoding="utf-8").endswith("\n")


def test_save_empty_conversation_writes_empty_file(tmp_path):
    target = tmp_path / "chat.jsonl"
    save_conversation(Conversation(), target)
    assert target.read_text() == ""


def test_save_replaces_existing_and_leaves_no_extra_files(tmp_path):
    target = tmp_path / "chat.jsonl"
    target.write_text("old junk\n")
    save_conversation(sample_conversation(), target)
    assert load_conversation(target) == sample_conversation()
    assert listing(tmp_path) == ["chat.jsonl"]


def test_save_goes_through_atomic_write(tmp_path, monkeypatch):
    used = []
    real = storage.atomic_write

    def spy(path, *args, **kwargs):
        used.append(Path(path))
        return real(path, *args, **kwargs)

    monkeypatch.setattr(storage, "atomic_write", spy)
    save_conversation(sample_conversation(), tmp_path / "chat.jsonl")
    assert used == [tmp_path / "chat.jsonl"]


def test_load_roundtrip_accepts_str_path(tmp_path):
    target = tmp_path / "chat.jsonl"
    save_conversation(sample_conversation(), str(target))
    loaded = load_conversation(str(target))
    assert isinstance(loaded, Conversation)
    assert loaded == sample_conversation()


def test_load_skips_blank_lines(tmp_path):
    target = tmp_path / "chat.jsonl"
    target.write_text('{"role": "user", "content": "hi"}\n\n  \n')
    assert load_conversation(target).to_api() == [{"role": "user", "content": "hi"}]


def test_load_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_conversation(tmp_path / "nope.jsonl")


def test_load_invalid_json_reports_line(tmp_path):
    target = tmp_path / "chat.jsonl"
    target.write_text('{"role": "user", "content": "hi"}\nnot json\n')
    with pytest.raises(ValueError, match=r"line 2\b"):
        load_conversation(target)


@pytest.mark.parametrize("bad", [
    '{"role": "robot", "content": "x"}',
    '{"role": "user"}',
    '{"role": "user", "content": "a"}\n{"role": "system", "content": "b"}',
])
def test_load_applies_conversation_rules(tmp_path, bad):
    target = tmp_path / "chat.jsonl"
    target.write_text(bad + "\n")
    with pytest.raises(ValueError):
        load_conversation(target)


roles = st.sampled_from(["user", "assistant"])


@given(st.one_of(st.none(), st.text()), st.lists(st.tuples(roles, st.text()), max_size=6))
def test_save_load_roundtrip_property(tmp_path_factory, system, rest):
    c = Conversation()
    if system is not None:
        c.add("system", system)
    for role, content in rest:
        c.add(role, content)
    target = tmp_path_factory.mktemp("conv") / "c.jsonl"
    save_conversation(c, target)
    assert load_conversation(target) == c
