import inspect

import pytest
from hypothesis import given
from hypothesis import strategies as st

from testkit import assert_not_imported, load_solution

sol = load_solution(__file__)
count_calls, retry, memoize = sol.count_calls, sol.retry, sol.memoize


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
    def __call__(self, seconds):
        self.append(seconds)


def assert_preserves_metadata(decorated, original):
    assert decorated.__name__ == original.__name__
    assert decorated.__doc__ == original.__doc__
    assert decorated.__wrapped__ is original


def sample(a, b=2, *, c=3):
    """Sample docstring."""
    return a + b + c


# --- count_calls --------------------------------------------------------------------------

def test_count_calls_counts_and_passes_through():
    f = count_calls(sample)
    assert f.calls == 0
    assert f(1) == 6
    assert f(1, 1, c=1) == 3
    assert f.calls == 2


def test_count_calls_metadata():
    assert_preserves_metadata(count_calls(sample), sample)


def test_count_calls_decorator_syntax():
    @count_calls
    def g():
        return None

    g()
    g()
    g()
    assert g.calls == 3


def test_count_calls_counts_raising_calls():
    @count_calls
    def boom():
        raise RuntimeError

    for _ in range(2):
        with pytest.raises(RuntimeError):
            boom()
    assert boom.calls == 2


def test_count_calls_independent_counters():
    f, g = count_calls(sample), count_calls(sample)
    f(1)
    f(1)
    g(1)
    assert (f.calls, g.calls) == (2, 1)


# --- retry: validation and shape ----------------------------------------------------------

@pytest.mark.parametrize("kwargs", [{"times": 0}, {"times": -1}, {"base_delay": -0.1}])
def test_retry_invalid_args_raise_at_factory_time(kwargs):
    with pytest.raises(ValueError):
        retry(**kwargs)


def test_retry_signature_keyword_only():
    params = inspect.signature(retry).parameters
    assert params["times"].default == 3
    for name in ("exceptions", "base_delay", "factor", "sleep"):
        assert params[name].kind is inspect.Parameter.KEYWORD_ONLY


def test_retry_metadata():
    assert_preserves_metadata(retry()(sample), sample)


def test_retry_success_first_try_no_sleep():
    sleeps = Sleeps()
    f = Flaky()
    assert retry(sleep=sleeps)(f)(1, k=2) == ("ok", (1,), {"k": 2})
    assert f.calls == 1
    assert sleeps == []


# --- retry: behaviour ---------------------------------------------------------------------

def test_retry_recovers_after_failures():
    sleeps = Sleeps()
    f = Flaky(ValueError(), ValueError())
    assert retry(times=3, sleep=sleeps)(f)() == ("ok", (), {})
    assert f.calls == 3
    assert sleeps == pytest.approx([0.1, 0.2])


def test_retry_gives_up_and_reraises_same_object():
    sleeps = Sleeps()
    errors = [ValueError("1"), ValueError("2"), ValueError("3")]
    f = Flaky(*errors)
    with pytest.raises(ValueError) as info:
        retry(times=3, sleep=sleeps)(f)()
    assert info.value is errors[-1]
    assert f.calls == 3
    assert sleeps == pytest.approx([0.1, 0.2])  # no sleep after the final attempt


def test_retry_times_one_means_single_attempt():
    sleeps = Sleeps()
    f = Flaky(ValueError())
    with pytest.raises(ValueError):
        retry(times=1, sleep=sleeps)(f)()
    assert f.calls == 1
    assert sleeps == []


def test_retry_custom_backoff():
    sleeps = Sleeps()
    f = Flaky(*[OSError() for _ in range(4)])
    retry(times=5, base_delay=1.0, factor=3.0, sleep=sleeps)(f)()
    assert sleeps == pytest.approx([1.0, 3.0, 9.0, 27.0])


def test_retry_zero_delay_still_calls_sleep():
    sleeps = Sleeps()
    retry(times=2, base_delay=0, sleep=sleeps)(Flaky(KeyError()))()
    assert sleeps == [0]


def test_retry_non_matching_exception_propagates_immediately():
    sleeps = Sleeps()
    f = Flaky(TypeError("nope"), "never")
    with pytest.raises(TypeError):
        retry(times=5, exceptions=ValueError, sleep=sleeps)(f)()
    assert f.calls == 1
    assert sleeps == []


def test_retry_exception_tuple_and_subclasses():
    sleeps = Sleeps()
    f = Flaky(ConnectionError(), TimeoutError(), FileNotFoundError())  # all OSError subclasses
    assert retry(times=4, exceptions=(KeyError, OSError), sleep=sleeps)(f)()[0] == "ok"
    assert f.calls == 4


def test_retry_mixed_matching_then_non_matching():
    sleeps = Sleeps()
    f = Flaky(ValueError(), KeyError())
    with pytest.raises(KeyError):
        retry(times=5, exceptions=ValueError, sleep=sleeps)(f)()
    assert f.calls == 2
    assert sleeps == pytest.approx([0.1])


def test_retry_default_does_not_catch_base_exceptions():
    sleeps = Sleeps()
    f = Flaky(KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        retry(sleep=sleeps)(f)()
    assert f.calls == 1


def test_retry_fresh_attempts_per_call():
    sleeps = Sleeps()
    f = Flaky(ValueError(), ValueError(), ValueError(), ValueError())
    g = retry(times=2, sleep=sleeps)(f)
    with pytest.raises(ValueError):
        g()
    with pytest.raises(ValueError):
        g()
    assert f.calls == 4
    assert g() == ("ok", (), {})


def test_retry_decorator_syntax():
    sleeps = Sleeps()
    state = {"n": 0}

    @retry(times=3, sleep=sleeps)
    def sometimes(x):
        """doc"""
        state["n"] += 1
        if state["n"] < 2:
            raise RuntimeError
        return x * 2

    assert sometimes(21) == 42
    assert sometimes.__name__ == "sometimes"


@given(st.integers(1, 8), st.integers(0, 10), st.floats(0, 5), st.floats(1, 4))
def test_retry_property(times, failures, base, factor):
    sleeps = Sleeps()
    f = Flaky(*[ValueError() for _ in range(failures)])
    g = retry(times=times, base_delay=base, factor=factor, sleep=sleeps)(f)
    if failures < times:
        assert g()[0] == "ok"
        assert f.calls == failures + 1
        assert len(sleeps) == failures
    else:
        with pytest.raises(ValueError):
            g()
        assert f.calls == times
        assert len(sleeps) == times - 1
    assert sleeps == pytest.approx([base * factor ** k for k in range(len(sleeps))])


# --- memoize ------------------------------------------------------------------------------

def make_counted(fn):
    calls = []

    def inner(*args, **kwargs):
        calls.append((args, kwargs))
        return fn(*args, **kwargs)

    inner.__name__ = fn.__name__
    inner.__doc__ = fn.__doc__
    return inner, calls


def test_memoize_metadata():
    assert_preserves_metadata(memoize(sample), sample)


def test_memoize_caches():
    inner, calls = make_counted(sample)
    f = memoize(inner)
    assert f(1) == 6
    assert f(1) == 6
    assert f(2) == 7
    assert len(calls) == 2
    assert (f.hits, f.misses) == (1, 2)


def test_memoize_kwargs_order_independent():
    inner, calls = make_counted(lambda a=0, b=0: a * 10 + b)
    f = memoize(inner)
    assert f(a=1, b=2) == 12
    assert f(b=2, a=1) == 12
    assert len(calls) == 1


def test_memoize_distinguishes_args():
    inner, calls = make_counted(lambda *a, **k: (a, k))
    f = memoize(inner)
    f(1, 2)
    f(2, 1)
    f(1, x=2)
    f(1, y=2)
    assert len(calls) == 4


@pytest.mark.parametrize("value", [None, 0, False, "", [], 0.0])
def test_memoize_caches_falsy(value):
    inner, calls = make_counted(lambda: value)
    f = memoize(inner)
    assert f() == value
    assert f() == value
    assert len(calls) == 1
    assert (f.hits, f.misses) == (1, 1)


def test_memoize_does_not_cache_exceptions():
    attempts = []

    @memoize
    def unstable(x):
        attempts.append(x)
        if len(attempts) == 1:
            raise RuntimeError("first time fails")
        return x

    with pytest.raises(RuntimeError):
        unstable(5)
    assert unstable(5) == 5
    assert unstable(5) == 5
    assert attempts == [5, 5]
    assert (unstable.hits, unstable.misses) == (1, 2)


def test_memoize_unhashable_raises_type_error():
    f = memoize(lambda x: x)
    with pytest.raises(TypeError):
        f([1, 2])
    with pytest.raises(TypeError):
        f(x={"a": 1})


def test_memoize_cache_clear():
    inner, calls = make_counted(sample)
    f = memoize(inner)
    f(1)
    f(1)
    f.cache_clear()
    assert (f.hits, f.misses) == (0, 0)
    f(1)
    assert len(calls) == 2
    assert (f.hits, f.misses) == (0, 1)


def test_memoize_independent_caches():
    f = memoize(lambda x: x + 1)
    g = memoize(lambda x: x + 2)
    assert (f(1), g(1)) == (2, 3)
    assert (f.misses, g.misses) == (1, 1)


def test_memoize_does_not_use_functools_cache():
    assert_not_imported(sol, ["functools.lru_cache", "functools.cache"])


@given(st.lists(st.integers(-5, 5), max_size=40))
def test_memoize_property(xs):
    inner, calls = make_counted(lambda x: x * x)
    f = memoize(inner)
    assert [f(x) for x in xs] == [x * x for x in xs]
    assert len(calls) == len(set(xs))
    assert f.misses == len(set(xs))
    assert f.hits == len(xs) - len(set(xs))
