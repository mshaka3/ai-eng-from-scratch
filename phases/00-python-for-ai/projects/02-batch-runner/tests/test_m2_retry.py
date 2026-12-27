import inspect

import pytest
from hypothesis import given
from hypothesis import strategies as st

from batch_runner.decorators import retry


class Boom(Exception):
    pass


class Flaky:
    """Callable that raises the given exceptions in order, then returns 'ok'."""

    def __init__(self, *errors):
        self.errors = list(errors)
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return ("ok", args, kwargs)


class Sleeps(list):
    """A fake `sleep` that records the delays instead of waiting."""

    def __call__(self, seconds):
        self.append(seconds)


def sample(a, b=2, *, c=3):
    """Sample docstring."""
    return a + b + c


# --- shape and validation -----------------------------------------------------------------

@pytest.mark.parametrize("kwargs", [{"times": 0}, {"times": -1}, {"base_delay": -0.1}])
def test_invalid_args_raise_when_retry_is_called(kwargs):
    with pytest.raises(ValueError):
        retry(**kwargs)


def test_signature_keyword_only():
    params = inspect.signature(retry).parameters
    assert params["times"].default == 3
    for name in ("exceptions", "base_delay", "backoff", "sleep"):
        assert params[name].kind is inspect.Parameter.KEYWORD_ONLY


def test_metadata():
    decorated = retry()(sample)
    assert decorated.__name__ == "sample"
    assert decorated.__doc__ == "Sample docstring."
    assert decorated.__wrapped__ is sample


def test_success_first_try_no_sleep():
    sleeps = Sleeps()
    f = Flaky()
    assert retry(sleep=sleeps)(f)(1, k=2) == ("ok", (1,), {"k": 2})
    assert f.calls == 1
    assert sleeps == []


def test_decorator_syntax():
    sleeps = Sleeps()
    state = {"n": 0}

    @retry(times=3, sleep=sleeps)
    def sometimes(x):
        """doc"""
        state["n"] += 1
        if state["n"] < 2:
            raise Boom
        return x * 2

    assert sometimes(21) == 42
    assert sometimes.__name__ == "sometimes"
    assert sleeps == pytest.approx([0.1])


# --- behaviour ----------------------------------------------------------------------------

def test_recovers_after_failures():
    sleeps = Sleeps()
    f = Flaky(ValueError(), ValueError())
    assert retry(times=3, sleep=sleeps)(f)() == ("ok", (), {})
    assert f.calls == 3
    assert sleeps == pytest.approx([0.1, 0.2])


def test_gives_up_and_reraises_same_object():
    sleeps = Sleeps()
    errors = [Boom("1"), Boom("2"), Boom("3")]
    f = Flaky(*errors)
    with pytest.raises(Boom) as info:
        retry(times=3, sleep=sleeps)(f)()
    assert info.value is errors[-1]
    assert f.calls == 3
    assert sleeps == pytest.approx([0.1, 0.2])  # no sleep after the final attempt


def test_times_one_means_single_attempt():
    sleeps = Sleeps()
    f = Flaky(Boom())
    with pytest.raises(Boom):
        retry(times=1, sleep=sleeps)(f)()
    assert f.calls == 1
    assert sleeps == []


def test_custom_backoff():
    sleeps = Sleeps()
    f = Flaky(*[OSError() for _ in range(4)])
    retry(times=5, base_delay=1.0, backoff=3.0, sleep=sleeps)(f)()
    assert sleeps == pytest.approx([1.0, 3.0, 9.0, 27.0])


def test_zero_delay_still_calls_sleep():
    sleeps = Sleeps()
    retry(times=2, base_delay=0, sleep=sleeps)(Flaky(KeyError()))()
    assert sleeps == [0]


# --- which exceptions are retried ---------------------------------------------------------

def test_non_matching_exception_propagates_immediately():
    sleeps = Sleeps()
    f = Flaky(TypeError("nope"))
    with pytest.raises(TypeError):
        retry(times=5, exceptions=ValueError, sleep=sleeps)(f)()
    assert f.calls == 1
    assert sleeps == []


def test_exception_tuple_and_subclasses():
    sleeps = Sleeps()
    f = Flaky(ConnectionError(), TimeoutError(), FileNotFoundError())  # all OSError subclasses
    assert retry(times=4, exceptions=(KeyError, OSError), sleep=sleeps)(f)()[0] == "ok"
    assert f.calls == 4


def test_mixed_matching_then_non_matching():
    sleeps = Sleeps()
    f = Flaky(ValueError(), KeyError())
    with pytest.raises(KeyError):
        retry(times=5, exceptions=ValueError, sleep=sleeps)(f)()
    assert f.calls == 2
    assert sleeps == pytest.approx([0.1])


def test_default_does_not_catch_base_exceptions():
    sleeps = Sleeps()
    f = Flaky(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        retry(sleep=sleeps)(f)()
    assert f.calls == 1


def test_fresh_attempts_per_call():
    sleeps = Sleeps()
    f = Flaky(Boom(), Boom(), Boom(), Boom())
    g = retry(times=2, sleep=sleeps)(f)
    with pytest.raises(Boom):
        g()
    with pytest.raises(Boom):
        g()
    assert f.calls == 4
    assert g() == ("ok", (), {})
    assert sleeps == pytest.approx([0.1, 0.1])  # the backoff restarts on every call


def test_default_sleep_is_time_sleep():
    import time

    assert inspect.signature(retry).parameters["sleep"].default is time.sleep


# --- properties ---------------------------------------------------------------------------

@given(st.integers(1, 8), st.integers(0, 10), st.floats(0, 5), st.floats(1, 4))
def test_retry_property(times, failures, base, backoff):
    sleeps = Sleeps()
    f = Flaky(*[ValueError() for _ in range(failures)])
    g = retry(times=times, base_delay=base, backoff=backoff, sleep=sleeps)(f)
    if failures < times:
        assert g()[0] == "ok"
        assert f.calls == failures + 1
        assert len(sleeps) == failures
    else:
        with pytest.raises(ValueError):
            g()
        assert f.calls == times
        assert len(sleeps) == times - 1
    assert sleeps == pytest.approx([base * backoff**k for k in range(len(sleeps))])
