import asyncio
import inspect
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from testkit import load_solution

sol = load_solution(__file__)
fetch_all, with_fallback, abatched = sol.fetch_all, sol.with_fallback, sol.abatched


class FakeClient:
    """Async client: returns prompt.upper() after a delay; tracks concurrency and cancellation."""

    def __init__(self, delays=None, errors=None, default_delay=0.01):
        self.delays = delays or {}
        self.errors = errors or {}
        self.default_delay = default_delay
        self.calls = []
        self.in_flight = 0
        self.max_in_flight = 0
        self.cancelled = []

    async def complete(self, prompt):
        self.calls.append(prompt)
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            await asyncio.sleep(self.delays.get(prompt, self.default_delay))
            if prompt in self.errors:
                raise self.errors[prompt]
            return prompt.upper()
        except asyncio.CancelledError:
            self.cancelled.append(prompt)
            raise
        finally:
            self.in_flight -= 1


def run(coro):
    return asyncio.run(coro)


# --- fetch_all ----------------------------------------------------------------------------

def test_fetch_all_is_coroutine_function():
    assert inspect.iscoroutinefunction(fetch_all)


def test_fetch_all_basic():
    c = FakeClient()
    assert run(fetch_all(c, ["a", "b", "c"])) == ["A", "B", "C"]
    assert sorted(c.calls) == ["a", "b", "c"]


def test_fetch_all_empty():
    assert run(fetch_all(FakeClient(), [])) == []


def test_fetch_all_preserves_input_order():
    c = FakeClient(delays={"slow": 0.08, "mid": 0.04, "fast": 0.0})
    assert run(fetch_all(c, ["slow", "mid", "fast"])) == ["SLOW", "MID", "FAST"]


def test_fetch_all_captures_exceptions_in_place():
    err = ValueError("bad prompt")
    c = FakeClient(errors={"b": err})
    out = run(fetch_all(c, ["a", "b", "c"]))
    assert out[0] == "A" and out[2] == "C"
    assert out[1] is err


def test_fetch_all_all_fail():
    c = FakeClient(errors={"a": KeyError("a"), "b": RuntimeError("b")})
    out = run(fetch_all(c, ["a", "b"]))
    assert isinstance(out[0], KeyError) and isinstance(out[1], RuntimeError)


def test_fetch_all_respects_and_uses_limit():
    c = FakeClient(default_delay=0.02)
    out = run(fetch_all(c, [f"p{i}" for i in range(20)], max_concurrency=5))
    assert out == [f"P{i}" for i in range(20)]
    assert c.max_in_flight == 5


def test_fetch_all_limit_larger_than_prompts():
    c = FakeClient(default_delay=0.02)
    run(fetch_all(c, [f"p{i}" for i in range(7)], max_concurrency=100))
    assert c.max_in_flight == 7


def test_fetch_all_limit_one_is_sequential():
    c = FakeClient()
    run(fetch_all(c, ["a", "b", "c"], max_concurrency=1))
    assert c.max_in_flight == 1


def test_fetch_all_is_actually_concurrent():
    c = FakeClient(default_delay=0.1)
    start = time.perf_counter()
    run(fetch_all(c, [f"p{i}" for i in range(10)], max_concurrency=10))
    assert time.perf_counter() - start < 0.6  # sequential would take >= 1.0s


@pytest.mark.parametrize("limit", [0, -1])
def test_fetch_all_invalid_limit(limit):
    with pytest.raises(ValueError):
        run(fetch_all(FakeClient(), ["a"], max_concurrency=limit))


def test_fetch_all_timeout_per_call():
    c = FakeClient(delays={"slow": 2.0}, default_delay=0.01)
    start = time.perf_counter()
    out = run(fetch_all(c, ["a", "slow", "b"], timeout=0.1))
    assert time.perf_counter() - start < 1.0
    assert out[0] == "A" and out[2] == "B"
    assert isinstance(out[1], TimeoutError)
    assert c.cancelled == ["slow"]
    assert c.in_flight == 0


def test_fetch_all_timeout_none_means_no_limit():
    c = FakeClient(delays={"slowish": 0.15})
    assert run(fetch_all(c, ["slowish"], timeout=None)) == ["SLOWISH"]


def test_fetch_all_timeout_is_per_call_not_total():
    # 6 calls of 0.05s with limit 2 take ~0.15s total; each call is well within 0.1s.
    c = FakeClient(default_delay=0.05)
    out = run(fetch_all(c, [f"p{i}" for i in range(6)], max_concurrency=2, timeout=0.1))
    assert out == [f"P{i}" for i in range(6)]


def test_fetch_all_duplicate_prompts():
    c = FakeClient()
    assert run(fetch_all(c, ["x", "x", "y"])) == ["X", "X", "Y"]
    assert len(c.calls) == 3


@settings(max_examples=25, deadline=None)
@given(st.lists(st.sampled_from(["a", "b", "c", "err"]), max_size=12), st.integers(1, 6))
def test_fetch_all_property(prompts, limit):
    c = FakeClient(errors={"err": RuntimeError("x")}, default_delay=0.001)
    out = run(fetch_all(c, prompts, max_concurrency=limit))
    assert len(out) == len(prompts)
    for p, r in zip(prompts, out, strict=True):
        if p == "err":
            assert isinstance(r, RuntimeError)
        else:
            assert r == p.upper()
    assert c.max_in_flight <= limit


# --- with_fallback ------------------------------------------------------------------------

def test_with_fallback_primary_success():
    primary, fallback = FakeClient(), FakeClient()
    assert run(with_fallback(primary, fallback, "hi", timeout=1.0)) == "HI"
    assert fallback.calls == []


def test_with_fallback_on_primary_error():
    primary = FakeClient(errors={"hi": ConnectionError()})
    fallback = FakeClient()
    assert run(with_fallback(primary, fallback, "hi", timeout=1.0)) == "HI"
    assert primary.calls == ["hi"] and fallback.calls == ["hi"]


def test_with_fallback_on_timeout_cancels_primary():
    primary = FakeClient(delays={"hi": 2.0})
    fallback = FakeClient()
    start = time.perf_counter()
    assert run(with_fallback(primary, fallback, "hi", timeout=0.05)) == "HI"
    assert time.perf_counter() - start < 1.0
    assert primary.cancelled == ["hi"]
    assert fallback.calls == ["hi"]


def test_with_fallback_no_timeout_on_fallback():
    primary = FakeClient(errors={"hi": RuntimeError()})
    fallback = FakeClient(delays={"hi": 0.15})
    assert run(with_fallback(primary, fallback, "hi", timeout=0.05)) == "HI"


def test_with_fallback_fallback_error_propagates():
    primary = FakeClient(errors={"hi": RuntimeError("p")})
    err = KeyError("f")
    fallback = FakeClient(errors={"hi": err})
    with pytest.raises(KeyError) as info:
        run(with_fallback(primary, fallback, "hi", timeout=1.0))
    assert info.value is err


# --- abatched -----------------------------------------------------------------------------

class AsyncCounting:
    def __init__(self, items, limit=10_000):
        self._it = iter(items)
        self.pulled = 0
        self.limit = limit

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.pulled >= self.limit:
            raise AssertionError("consumed too many items: not lazy")
        await asyncio.sleep(0)
        try:
            item = next(self._it)
        except StopIteration:
            raise StopAsyncIteration from None
        self.pulled += 1
        return item


async def collect(aiter):
    return [x async for x in aiter]


def test_abatched_basic():
    assert run(collect(abatched(AsyncCounting(range(7)), 3))) == [[0, 1, 2], [3, 4, 5], [6]]


def test_abatched_empty_and_exact():
    assert run(collect(abatched(AsyncCounting([]), 2))) == []
    assert run(collect(abatched(AsyncCounting("abcd"), 2))) == [["a", "b"], ["c", "d"]]


def test_abatched_works_with_async_generator():
    async def gen():
        for i in range(5):
            await asyncio.sleep(0)
            yield i

    assert run(collect(abatched(gen(), 2))) == [[0, 1], [2, 3], [4]]


@pytest.mark.parametrize("n", [0, -2])
def test_abatched_invalid_n_raises_at_call_time(n):
    with pytest.raises(ValueError):
        abatched(AsyncCounting([1]), n)


def test_abatched_is_lazy():
    async def main():
        src = AsyncCounting(range(1_000), limit=10)
        it = abatched(src, 4)
        first = await it.__anext__()
        return first, src.pulled

    first, pulled = run(main())
    assert first == [0, 1, 2, 3]
    assert pulled <= 5


@given(st.lists(st.integers(), max_size=30), st.integers(1, 8))
def test_abatched_property(items, n):
    out = run(collect(abatched(AsyncCounting(items), n)))
    assert [x for b in out for x in b] == items
    assert all(len(b) == n for b in out[:-1])
    assert all(type(b) is list for b in out)
