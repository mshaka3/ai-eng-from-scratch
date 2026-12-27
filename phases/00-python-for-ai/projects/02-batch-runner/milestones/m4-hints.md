# Hints: P2 · M4 · Timeouts, fallbacks and a usage report

Open one hint at a time.

<details><summary>Hint 1: one helper per call</summary>

Inside `run_batch`, write a small `async def call(client, prompt)` that counts the call, applies the timeout, counts a timeout if one happens, and re-raises. Both the primary and the fallback go through it, so the counting lives in one place.
</details>

<details><summary>Hint 2: a timeout of <code>None</code></summary>

`asyncio.wait_for(aw, None)` means "no timeout", so you don't need a special case.
</details>

<details><summary>Hint 3: one helper per prompt</summary>

As in M3, write `async def one(prompt) -> Result` that does everything for one prompt (primary, then maybe fallback) and returns a `Result`. Run one `one(p)` per prompt with `gather`.
</details>

<details><summary>Hint 4: the limit covers the fallback too</summary>

Hold the semaphore for the whole of `one`, primary *and* fallback, not just around the primary call.
</details>

<details><summary>Hint 5: catching vs. cancelling</summary>

`TimeoutError` is an `Exception`, so `except Exception as e` catches failures and timeouts alike. Check `isinstance(e, TimeoutError)` or catch `TimeoutError` first where you need to tell them apart. `CancelledError` is not an `Exception`, so it passes through untouched.
</details>

<details><summary>Hint 6: where the counters live</summary>

Create one `Usage()` at the start of `run_batch`. The inner helpers are closures over it and can do `usage.calls += 1` without `nonlocal`, because they mutate the object rather than rebinding the name.
</details>
