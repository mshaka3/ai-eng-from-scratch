import asyncio
import inspect
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from batch_runner.runner import abatched, run_all


class Boom(Exception):
    pass


class FakeClient:
    """Async client: returns prompt.upper() after a delay; tracks concurrency."""

    def __init__(self, delays=None, errors=None, default_delay=0.01):
        self.delays = delays or {}
        self.errors = errors or {}
        self.default_delay = default_delay
        self.calls = []
        self.in_flight = 0
        self.max_in_flight = 0

    async def complete(self, prompt):
        self.calls.append(prompt)
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            await asyncio.sleep(self.delays.get(prompt, self.default_delay))
            if prompt in self.errors:
                raise self.errors[prompt]
            return prompt.upper()
        finally:
            self.in_flight -= 1


# A broken concurrency limit can hang forever; fail fast instead.
pytestmark = pytest.mark.timeout(10)


def run(coro):
    return asyncio.run(coro)


# --- run_all: basics ----------------------------------------------------------------------

def test_run_all_is_coroutine_function():
    assert inspect.iscoroutinefunction(run_all)


def test_run_all_basic():
    c = FakeClient()
    assert run(run_all(c, ["a", "b", "c"])) == ["A", "B", "C"]
    assert sorted(c.calls) == ["a", "b", "c"]


def test_run_all_empty():
    assert run(run_all(FakeClient(), [])) == []


def test_run_all_preserves_input_order():
    c = FakeClient(delays={"slow": 0.08, "mid": 0.04, "fast": 0.0})
    assert run(run_all(c, ["slow", "mid", "fast"])) == ["SLOW", "MID", "FAST"]


def test_run_all_duplicate_prompts():
    c = FakeClient()
    assert run(run_all(c, ["x", "x", "y"])) == ["X", "X", "Y"]
    assert len(c.calls) == 3


# --- run_all: failures --------------------------------------------------------------------

def test_run_all_captures_exceptions_in_place():
    err = Boom("bad prompt")
    c = FakeClient(errors={"b": err})
    out = run(run_all(c, ["a", "b", "c"]))
    assert out[0] == "A" and out[2] == "C"
    assert out[1] is err


def test_run_all_all_fail():
    c = FakeClient(errors={"a": KeyError("a"), "b": Boom("b")})
    out = run(run_all(c, ["a", "b"]))
    assert isinstance(out[0], KeyError) and isinstance(out[1], Boom)


def test_run_all_failure_does_not_stop_slower_calls():
    c = FakeClient(delays={"slow": 0.05}, errors={"fast": Boom()}, default_delay=0.0)
    out = run(run_all(c, ["fast", "slow"]))
    assert isinstance(out[0], Boom) and out[1] == "SLOW"


# --- run_all: concurrency -----------------------------------------------------------------

def test_run_all_respects_and_uses_limit():
    c = FakeClient(default_delay=0.02)
    out = run(run_all(c, [f"p{i}" for i in range(20)], max_concurrency=5))
    assert out == [f"P{i}" for i in range(20)]
    assert c.max_in_flight == 5


def test_run_all_default_limit_is_five():
    c = FakeClient(default_delay=0.02)
    run(run_all(c, [f"p{i}" for i in range(12)]))
    assert c.max_in_flight == 5


def test_run_all_limit_larger_than_prompts():
    c = FakeClient(default_delay=0.02)
    run(run_all(c, [f"p{i}" for i in range(7)], max_concurrency=100))
    assert c.max_in_flight == 7


def test_run_all_limit_one_is_sequential():
    c = FakeClient()
    run(run_all(c, ["a", "b", "c"], max_concurrency=1))
    assert c.max_in_flight == 1


def test_run_all_limit_holds_when_calls_fail():
    c = FakeClient(errors={f"p{i}": Boom() for i in range(0, 12, 2)}, default_delay=0.01)
    run(run_all(c, [f"p{i}" for i in range(12)], max_concurrency=3))
    assert c.max_in_flight == 3


def test_run_all_is_actually_concurrent():
    c = FakeClient(default_delay=0.1)
    start = time.perf_counter()
    run(run_all(c, [f"p{i}" for i in range(10)], max_concurrency=10))
    assert time.perf_counter() - start < 0.6  # one at a time would take >= 1.0s


@pytest.mark.parametrize("limit", [0, -1])
def test_run_all_invalid_limit(limit):
    with pytest.raises(ValueError):
        run(run_all(FakeClient(), ["a"], max_concurrency=limit))


@settings(max_examples=25, deadline=None)
@given(st.lists(st.sampled_from(["a", "b", "c", "err"]), max_size=12), st.integers(1, 6))
def test_run_all_property(prompts, limit):
    c = FakeClient(errors={"err": Boom("x")}, default_delay=0.001)
    out = run(run_all(c, prompts, max_concurrency=limit))
    assert len(out) == len(prompts)
    for p, r in zip(prompts, out, strict=True):
        if p == "err":
            assert isinstance(r, Boom)
        else:
            assert r == p.upper()
    assert c.max_in_flight == min(limit, len(prompts))


# --- abatched -----------------------------------------------------------------------------

class AsyncCounting:
    """An async iterator over `items` that counts how many items were pulled."""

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
        first = await anext(it)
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
