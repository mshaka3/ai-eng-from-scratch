import inspect
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from testkit import load_solution

sol = load_solution(__file__)
Timer, temporary_attr, atomic_write = sol.Timer, sol.temporary_attr, sol.atomic_write


class FakeClock:
    def __init__(self, *times):
        self.times = list(times)
        self.calls = 0

    def __call__(self):
        self.calls += 1
        return self.times.pop(0)


class Box:
    pass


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


# --- temporary_attr -----------------------------------------------------------------------

def test_temporary_attr_is_generator_based():
    assert inspect.isgeneratorfunction(getattr(temporary_attr, "__wrapped__", None))


def test_temporary_attr_sets_and_restores():
    b = Box()
    b.mode = "train"
    with temporary_attr(b, "mode", "eval") as y:
        assert y is None
        assert b.mode == "eval"
    assert b.mode == "train"


def test_temporary_attr_restores_on_exception():
    b = Box()
    b.mode = "train"
    with pytest.raises(KeyError):
        with temporary_attr(b, "mode", "eval"):
            raise KeyError("x")
    assert b.mode == "train"


def test_temporary_attr_deletes_new_attribute():
    b = Box()
    with temporary_attr(b, "fresh", 1):
        assert b.fresh == 1
    assert not hasattr(b, "fresh")


def test_temporary_attr_deletes_new_attribute_on_exception():
    class Boom(Exception):
        pass

    b = Box()
    with pytest.raises(Boom):
        with temporary_attr(b, "fresh", 1):
            raise Boom
    assert not hasattr(b, "fresh")


@pytest.mark.parametrize("original", [None, 0, False, ""])
def test_temporary_attr_restores_falsy_original(original):
    b = Box()
    b.x = original
    with temporary_attr(b, "x", "temp"):
        pass
    assert hasattr(b, "x") and b.x == original


def test_temporary_attr_nested():
    b = Box()
    b.x = 1
    with temporary_attr(b, "x", 2):
        with temporary_attr(b, "x", 3):
            assert b.x == 3
        assert b.x == 2
    assert b.x == 1


def test_temporary_attr_on_module():
    import math

    with temporary_attr(math, "pi", 3):
        assert math.pi == 3
    assert math.pi == pytest.approx(3.14159, abs=1e-5)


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
