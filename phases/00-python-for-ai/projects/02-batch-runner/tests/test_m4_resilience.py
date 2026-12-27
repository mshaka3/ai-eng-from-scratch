import asyncio
import dataclasses
import inspect
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from batch_runner.resilience import Result, Usage, run_batch, with_fallback


class Boom(Exception):
    pass


class Tracker:
    """Counts calls in flight across every client that shares it."""

    def __init__(self):
        self.in_flight = 0
        self.max_in_flight = 0


class FakeClient:
    """Async client: returns f"{name}:{prompt}" after a delay; tracks calls and cancellation."""

    def __init__(self, name, *, delays=None, errors=None, default_delay=0.0, tracker=None):
        self.name = name
        self.delays = delays or {}
        self.errors = errors or {}
        self.default_delay = default_delay
        self.tracker = tracker or Tracker()
        self.calls = []
        self.cancelled = []

    async def complete(self, prompt):
        self.calls.append(prompt)
        t = self.tracker
        t.in_flight += 1
        t.max_in_flight = max(t.max_in_flight, t.in_flight)
        try:
            await asyncio.sleep(self.delays.get(prompt, self.default_delay))
            if prompt in self.errors:
                raise self.errors[prompt]
            return f"{self.name}:{prompt}"
        except asyncio.CancelledError:
            self.cancelled.append(prompt)
            raise
        finally:
            t.in_flight -= 1


SLOW = 5.0  # longer than any test runs; a call this slow only ends by being cancelled
TIMEOUT = 0.05

# A broken limit or a missing timeout can hang forever; fail fast instead.
pytestmark = pytest.mark.timeout(10)


def run(coro):
    return asyncio.run(coro)


# --- Result and Usage ---------------------------------------------------------------------

def test_result_ok():
    assert Result("p", text="t").ok is True
    assert Result("p", text="").ok is True  # an empty completion is still a success
    assert Result("p", error=Boom()).ok is False


def test_usage_defaults_to_zero():
    assert Usage() == Usage(calls=0, timeouts=0, fallbacks=0, failures=0)


# --- with_fallback ------------------------------------------------------------------------

def test_with_fallback_primary_success():
    primary, fallback = FakeClient("P"), FakeClient("F")
    assert run(with_fallback(primary, fallback, "hi")) == "P:hi"
    assert fallback.calls == []


def test_with_fallback_on_primary_error():
    primary = FakeClient("P", errors={"hi": ConnectionError()})
    fallback = FakeClient("F")
    assert run(with_fallback(primary, fallback, "hi", timeout=1.0)) == "F:hi"
    assert primary.calls == ["hi"] and fallback.calls == ["hi"]


def test_with_fallback_on_timeout_cancels_primary():
    primary = FakeClient("P", delays={"hi": SLOW})
    fallback = FakeClient("F")
    start = time.perf_counter()
    assert run(with_fallback(primary, fallback, "hi", timeout=TIMEOUT)) == "F:hi"
    assert time.perf_counter() - start < 1.0
    assert primary.cancelled == ["hi"]


def test_with_fallback_timeout_applies_to_fallback_too():
    primary = FakeClient("P", errors={"hi": Boom()})
    fallback = FakeClient("F", delays={"hi": SLOW})
    with pytest.raises(TimeoutError):
        run(with_fallback(primary, fallback, "hi", timeout=TIMEOUT))
    assert fallback.cancelled == ["hi"]


def test_with_fallback_timeout_none_means_no_limit():
    primary = FakeClient("P", delays={"hi": 0.15})
    assert run(with_fallback(primary, FakeClient("F"), "hi", timeout=None)) == "P:hi"


def test_with_fallback_fallback_error_propagates():
    primary = FakeClient("P", errors={"hi": Boom("p")})
    err = KeyError("f")
    fallback = FakeClient("F", errors={"hi": err})
    with pytest.raises(KeyError) as info:
        run(with_fallback(primary, fallback, "hi", timeout=1.0))
    assert info.value is err


@pytest.mark.parametrize("timeout", [0, -1.0])
def test_with_fallback_invalid_timeout(timeout):
    primary, fallback = FakeClient("P"), FakeClient("F")
    with pytest.raises(ValueError):
        run(with_fallback(primary, fallback, "hi", timeout=timeout))
    assert primary.calls == []


# --- run_batch: basics --------------------------------------------------------------------

def test_run_batch_is_coroutine_function():
    assert inspect.iscoroutinefunction(run_batch)


def test_run_batch_all_succeed():
    primary = FakeClient("P")
    results, usage = run(run_batch(primary, ["a", "b"]))
    assert results == [Result("a", text="P:a"), Result("b", text="P:b")]
    assert usage == Usage(calls=2, timeouts=0, fallbacks=0, failures=0)


def test_run_batch_empty():
    results, usage = run(run_batch(FakeClient("P"), []))
    assert results == [] and usage == Usage()


def test_run_batch_preserves_input_order():
    primary = FakeClient("P", delays={"slow": 0.08, "mid": 0.04})
    results, _ = run(run_batch(primary, ["slow", "mid", "fast"]))
    assert [r.prompt for r in results] == ["slow", "mid", "fast"]
    assert [r.text for r in results] == ["P:slow", "P:mid", "P:fast"]


# --- run_batch: failures without a fallback -----------------------------------------------

def test_run_batch_error_is_captured():
    err = Boom("bad")
    primary = FakeClient("P", errors={"b": err})
    results, usage = run(run_batch(primary, ["a", "b", "c"]))
    assert results[1] == Result("b", error=err)
    assert results[1].error is err
    assert [r.ok for r in results] == [True, False, True]
    assert usage == Usage(calls=3, timeouts=0, fallbacks=0, failures=1)


def test_run_batch_timeout_is_captured_and_cancelled():
    primary = FakeClient("P", delays={"b": SLOW})
    start = time.perf_counter()
    results, usage = run(run_batch(primary, ["a", "b"], timeout=TIMEOUT))
    assert time.perf_counter() - start < 1.0
    assert results[0] == Result("a", text="P:a")
    assert isinstance(results[1].error, TimeoutError) and results[1].text is None
    assert primary.cancelled == ["b"]
    assert usage == Usage(calls=2, timeouts=1, fallbacks=0, failures=1)


def test_run_batch_timeout_is_per_call_not_total():
    # 6 calls of 0.03s with limit 2 take ~0.09s in total; each one is well within 0.2s.
    primary = FakeClient("P", default_delay=0.03)
    results, usage = run(run_batch(primary, [f"p{i}" for i in range(6)], timeout=0.2,
                                   max_concurrency=2))
    assert all(r.ok for r in results)
    assert usage.timeouts == 0


# --- run_batch: fallback ------------------------------------------------------------------

def test_run_batch_falls_back_on_error_and_timeout():
    primary = FakeClient("P", errors={"b": Boom()}, delays={"c": SLOW})
    fallback = FakeClient("F")
    results, usage = run(run_batch(primary, ["a", "b", "c"], fallback=fallback, timeout=TIMEOUT))
    assert results == [
        Result("a", text="P:a"),
        Result("b", text="F:b", used_fallback=True),
        Result("c", text="F:c", used_fallback=True),
    ]
    assert sorted(fallback.calls) == ["b", "c"]
    assert usage == Usage(calls=5, timeouts=1, fallbacks=2, failures=0)


def test_run_batch_fallback_failure_records_fallback_error():
    primary_err, fallback_err = Boom("primary"), KeyError("fallback")
    primary = FakeClient("P", errors={"a": primary_err})
    fallback = FakeClient("F", errors={"a": fallback_err})
    results, usage = run(run_batch(primary, ["a"], fallback=fallback))
    assert results[0].error is fallback_err
    assert results[0].used_fallback is True and results[0].text is None
    assert usage == Usage(calls=2, timeouts=0, fallbacks=1, failures=1)


def test_run_batch_both_time_out():
    primary = FakeClient("P", delays={"a": SLOW})
    fallback = FakeClient("F", delays={"a": SLOW})
    results, usage = run(run_batch(primary, ["a"], fallback=fallback, timeout=TIMEOUT))
    assert isinstance(results[0].error, TimeoutError) and results[0].used_fallback
    assert usage == Usage(calls=2, timeouts=2, fallbacks=1, failures=1)


def test_run_batch_fallback_unused_when_primary_succeeds():
    fallback = FakeClient("F")
    run(run_batch(FakeClient("P"), ["a", "b"], fallback=fallback))
    assert fallback.calls == []


# --- run_batch: concurrency and validation ------------------------------------------------

def test_run_batch_limit_counts_fallback_calls():
    tracker = Tracker()
    primary = FakeClient("P", errors={f"p{i}": Boom() for i in range(12)}, default_delay=0.01,
                         tracker=tracker)
    fallback = FakeClient("F", default_delay=0.01, tracker=tracker)
    results, _ = run(run_batch(primary, [f"p{i}" for i in range(12)], fallback=fallback,
                               max_concurrency=3))
    assert all(r.ok for r in results)
    assert tracker.max_in_flight == 3


def test_run_batch_respects_and_uses_limit():
    primary = FakeClient("P", default_delay=0.02)
    run(run_batch(primary, [f"p{i}" for i in range(20)], max_concurrency=4))
    assert primary.tracker.max_in_flight == 4


def test_run_batch_default_limit_is_five():
    primary = FakeClient("P", default_delay=0.02)
    run(run_batch(primary, [f"p{i}" for i in range(12)]))
    assert primary.tracker.max_in_flight == 5


@pytest.mark.parametrize("kwargs", [{"max_concurrency": 0}, {"timeout": 0}, {"timeout": -2.0}])
def test_run_batch_invalid_args(kwargs):
    primary = FakeClient("P")
    with pytest.raises(ValueError):
        run(run_batch(primary, ["a"], **kwargs))
    assert primary.calls == []


def test_run_batch_results_are_dataclass_instances():
    results, usage = run(run_batch(FakeClient("P"), ["a"]))
    assert dataclasses.is_dataclass(results[0]) and isinstance(results[0], Result)
    assert isinstance(usage, Usage)


# --- properties ---------------------------------------------------------------------------

BEHAVIOURS = ["ok", "err", "slow"]


def make_client(name, plan, tracker):
    """plan maps prompt -> behaviour for this client."""
    errors = {p: Boom(p) for p, b in plan.items() if b == "err"}
    delays = {p: SLOW for p, b in plan.items() if b == "slow"}
    return FakeClient(name, errors=errors, delays=delays, tracker=tracker)


@settings(max_examples=25, deadline=None)
@given(
    st.lists(st.tuples(st.sampled_from(BEHAVIOURS), st.sampled_from(BEHAVIOURS)), max_size=8),
    st.booleans(),
)
def test_run_batch_property(plans, with_fb):
    prompts = [f"q{i}" for i in range(len(plans))]
    tracker = Tracker()
    primary = make_client("P", {p: pb for p, (pb, _) in zip(prompts, plans, strict=True)}, tracker)
    fallback = make_client("F", {p: fb for p, (_, fb) in zip(prompts, plans, strict=True)}, tracker)
    results, usage = run(run_batch(primary, prompts, fallback=fallback if with_fb else None,
                                   timeout=TIMEOUT, max_concurrency=10))

    expected_calls = expected_timeouts = expected_fallbacks = expected_failures = 0
    for prompt, (pb, fb), r in zip(prompts, plans, results, strict=True):
        assert r.prompt == prompt
        assert (r.text is None) != (r.error is None)
        expected_calls += 1
        expected_timeouts += pb == "slow"
        if pb == "ok":
            assert r == Result(prompt, text=f"P:{prompt}")
            continue
        if not with_fb:
            assert not r.used_fallback
            assert isinstance(r.error, TimeoutError if pb == "slow" else Boom)
            expected_failures += 1
            continue
        assert r.used_fallback
        expected_calls += 1
        expected_fallbacks += 1
        expected_timeouts += fb == "slow"
        if fb == "ok":
            assert r.text == f"F:{prompt}"
        else:
            assert isinstance(r.error, TimeoutError if fb == "slow" else Boom)
            expected_failures += 1

    assert len(results) == len(prompts)
    assert usage == Usage(calls=expected_calls, timeouts=expected_timeouts,
                          fallbacks=expected_fallbacks, failures=expected_failures)
    assert tracker.in_flight == 0
