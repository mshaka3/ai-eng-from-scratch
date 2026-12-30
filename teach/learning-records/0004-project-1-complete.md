# Project 1 (chat toolkit) complete: the Phase 0 OOP, Protocol, generator and context-manager core

The learner finished all five Milestones of Project 1 (classes and dataclasses, Protocols, generators, context managers, and wiring them into a chat loop with all-or-nothing updates). They can now build on: dataclasses with field defaults, structural typing with `Protocol`, lazy generators and their life cycle (`break`/`close`), `@contextmanager` with full cleanup, and EAFP error handling that catches only what it can handle.

**Evidence:** 201/201 tests, ruff and pyright clean, final re-review on 2026-12-30 (`phases/00-python-for-ai/projects/01-chat-toolkit/REVIEWS.md`). Declined one suggestion (a shared helper for `chat`/`chat_stream`) with a reasonable argument: they weigh readability against deduplication themselves.

**Implications:** Project 2 (decorators, retry, asyncio) can assume this floor. Still watch for the repeated slip of keeping a hand-written `__init__` in a dataclass (M1 and M5).
