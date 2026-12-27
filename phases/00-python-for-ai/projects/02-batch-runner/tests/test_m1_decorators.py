import pytest
from hypothesis import given
from hypothesis import strategies as st

import batch_runner.decorators as decorators
from batch_runner.decorators import count_calls, memoize
from testkit import assert_not_imported


class Boom(Exception):
    pass


def assert_preserves_metadata(decorated, original):
    assert decorated.__name__ == original.__name__
    assert decorated.__doc__ == original.__doc__
    assert decorated.__wrapped__ is original


def sample(a, b=2, *, c=3):
    """Sample docstring."""
    return a + b + c


def make_counted(fn):
    """Wrap `fn` so the test can see every call that reaches it."""
    calls = []

    def inner(*args, **kwargs):
        calls.append((args, kwargs))
        return fn(*args, **kwargs)

    return inner, calls


# --- count_calls: basics ------------------------------------------------------------------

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
    def greet(name):
        """Say hello."""
        return f"hello {name}"

    assert greet("ada") == "hello ada"
    assert greet(name="bob") == "hello bob"
    assert greet.calls == 2
    assert greet.__name__ == "greet"


# --- count_calls: edge cases --------------------------------------------------------------

def test_count_calls_counts_raising_calls():
    def boom():
        raise Boom

    f = count_calls(boom)
    for _ in range(2):
        with pytest.raises(Boom):
            f()
    assert f.calls == 2


def test_count_calls_independent_counters():
    f, g = count_calls(sample), count_calls(sample)
    f(1)
    f(1)
    g(1)
    assert (f.calls, g.calls) == (2, 1)


def test_count_calls_returns_none_results():
    f = count_calls(lambda: None)
    assert f() is None
    assert f.calls == 1


# --- memoize: basics ----------------------------------------------------------------------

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


def test_memoize_decorator_syntax():
    seen = []

    @memoize
    def square(x):
        """Square a number."""
        seen.append(x)
        return x * x

    assert [square(3), square(3), square(4)] == [9, 9, 16]
    assert seen == [3, 4]
    assert square.__name__ == "square"


# --- memoize: edge cases ------------------------------------------------------------------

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
    f(1, x=3)
    assert len(calls) == 5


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

    def unstable(x):
        attempts.append(x)
        if len(attempts) == 1:
            raise Boom("first time fails")
        return x

    f = memoize(unstable)
    with pytest.raises(Boom):
        f(5)
    assert f(5) == 5
    assert f(5) == 5
    assert attempts == [5, 5]
    assert (f.hits, f.misses) == (1, 2)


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
    assert_not_imported(decorators, ["functools.lru_cache", "functools.cache"])


# --- properties ---------------------------------------------------------------------------

@given(st.lists(st.integers(-5, 5), max_size=40))
def test_memoize_property(xs):
    inner, calls = make_counted(lambda x: x * x)
    f = memoize(inner)
    assert [f(x) for x in xs] == [x * x for x in xs]
    assert len(calls) == len(set(xs))
    assert f.misses == len(set(xs))
    assert f.hits == len(xs) - len(set(xs))


@given(st.lists(st.booleans(), max_size=30))
def test_count_calls_property(raises):
    def maybe(r):
        if r:
            raise Boom
        return r

    f = count_calls(maybe)
    for r in raises:
        if r:
            with pytest.raises(Boom):
                f(r)
        else:
            assert f(r) is False
    assert f.calls == len(raises)
