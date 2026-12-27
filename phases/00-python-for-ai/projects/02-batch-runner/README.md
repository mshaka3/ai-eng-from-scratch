# P2 · Batch runner

Sooner or later every AI application sends thousands of prompts to an LLM API: to label a dataset, to run an eval, to embed a corpus. The API is slow, it costs money per call, it rate-limits you, and it fails at random. In this Project you build the small library that makes such a batch job safe to run: counting and caching calls, retrying with backoff, running calls concurrently under a cap, timing out the ones that hang, and falling back to a second provider.

Every client in this Project is a fake that runs offline, so the tests are free and deterministic. Phase 5 plugs a real API into the same shapes.

## Milestones

Work in order. Each Milestone has a lesson, Instructions, Hints and its own tests.

| # | Milestone | You build | Tests |
|---|---|---|---|
| M1 | [Decorators](milestones/m1-decorators.md) · [Hints](milestones/m1-hints.md) | `count_calls`, `memoize` | `test_m1_decorators.py` |
| M2 | [Retry with backoff](milestones/m2-retry.md) · [Hints](milestones/m2-hints.md) | `@retry(times=..., backoff=...)` | `test_m2_retry.py` |
| M3 | [Concurrent calls with asyncio](milestones/m3-async.md) · [Hints](milestones/m3-hints.md) | `run_all` with a concurrency cap, `abatched` | `test_m3_async.py` |
| M4 | [Timeouts, fallbacks and a usage report](milestones/m4-resilience.md) · [Hints](milestones/m4-hints.md) | `with_fallback`, `run_batch` returning `Result`s and `Usage` | `test_m4_resilience.py` |

**After each Milestone, ask for a Review** (for example, "review P2 M1"). Findings are appended to [`REVIEWS.md`](REVIEWS.md).

## Layout

```
02-batch-runner/
  batch_runner/
    decorators.py     # M1, M2
    runner.py         # M3: the AsyncLLMClient Protocol, run_all, abatched
    resilience.py     # M4: Result, Usage, with_fallback, run_batch
  milestones/         # lessons, Instructions and Hints
  tests/              # one test file per Milestone
  REVIEWS.md
```

Every function you write already exists in the package as a typed stub that raises `NotImplementedError`, with a `# TODO (Mn)` marker for the Milestone it belongs to. Replace the stubs; keep the names and signatures.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/02-batch-runner/tests/test_m1_decorators.py   # one Milestone
uv run pytest phases/00-python-for-ai/projects/02-batch-runner                               # everything
uv run pyright phases/00-python-for-ai/projects/02-batch-runner/batch_runner
uv run ruff check phases/00-python-for-ai/projects/02-batch-runner
```

Tests for later Milestones fail until you reach them; that's expected.
