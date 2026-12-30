# Context managers built both ways; two misconceptions corrected

The learner built a class-based context manager (`Timer`) and a generator-based one (`atomic_write`, with `@contextmanager`, `try`/`except BaseException`/bare `raise`). Two misconceptions came up and were corrected: using truthiness (`if self.elapsed:`) to mean "was it set" (fails on `0.0`), and negating a two-way check with `or` (`mode != "w" or mode != "wb"` is always true; `not in` is the idiom).

**Evidence:** Project 1 Milestone 4, 39/40 tests passing at the first Review (2026-12-29); the remaining failure is cleanup after a failed `os.replace`. Lesson 1 (atomic write) resolved the "which file is the target" confusion.

**Implications:** watch for truthiness-vs-`None` and De Morgan slips in later code (M5, Project 2's retry/fallback logic). Cleanup must cover *every* step that can fail after a resource is created, not only the caller's block.
