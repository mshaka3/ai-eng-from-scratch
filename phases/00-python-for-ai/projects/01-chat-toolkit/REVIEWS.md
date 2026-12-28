# Reviews: P1 · Chat toolkit

Reviews are appended here after each Milestone.

## M1 · Classes and dataclasses (2026-12-27)

**Checks:** tests 58/60 (2 new tests, see below) · ruff: 1 error · pyright: clean.

Good: `Role` members in the class body, `frozen=True`, `field(default_factory=list)`, deleting the starter `__init__`, `.value` in `to_api`, `reversed()` in `last`. The core model is right.

### Must fix

1. **Leftover debug `print`** in `from_api` (line 72). It prints `False` every time a message is loaded. Remove debug prints before asking for a Review.
2. **`from_api` treats "wrong type" as "missing".** `{"role": 1, ...}` and `{"content": None, ...}` raise `ValueError("missing ...")`, but the keys aren't missing. They're present with the wrong type, and the Instructions say `from_api` applies the rules of `add`, so that's a `TypeError`. The cause: `dict.get()` returns `None` both when the key is missing and when its value is `None`, so you can't tell the two apart. Check the key itself instead (`"role" in item`). *New test: `test_from_api_applies_validation`.*
3. **`last(5)` returns `None` silently.** The Instructions say `last` uses "the same conversion rules as `add`", so a non-string, non-`Role` value is a `TypeError`. *New test: `test_last_role_wrong_type`.*
4. **ruff E501**: line 44 is too long. Fixing item 6 below shortens it.

The tests missed items 2 and 3, so two tests were added (validated against the reference solution). Expect 2 red tests until they're fixed.

### Should fix

5. **The role conversion is written twice** (`add` and `last`), and `from_api` re-checks role and content itself. Three copies of one rule drift apart, as items 2 and 3 show. Write it once, as a small helper such as `def _to_role(value: Role | str) -> Role` that converts or raises, and call it from `add` and `last`. Then `from_api` only needs to check that the keys exist and call `cls().add(...)` for each item: `add` and `Message` already validate everything else.
6. **Error messages copy the spec instead of describing the problem.** "An unknown role string raises ValueError" tells the reader nothing about *their* input. Say what was wrong, with the value: `f"unknown role: {value!r}"`. (`!r` shows the repr, so `'usr'` appears with its quotes.)
7. **`from_api` builds `Conversation()` instead of `cls()`.** Inside a classmethod, use `cls`, so a subclass's `from_api` returns the subclass.
8. **Prefer `isinstance` over `type(x) is ...`.** `isinstance` is the idiomatic check, and it accepts subclasses. `type(role) is str` only works in `add` because it relies on a subtle fact: a `Role` member is a `str` but its `type()` isn't `str`. With `isinstance`, check the more specific type first: `if isinstance(value, Role): ... elif isinstance(value, str): ... else: raise TypeError`.

### Nice to have

9. **Truthiness:** `len(self.messages) > 0` is written `self.messages` in Python, because empty lists are falsy: `return self.messages[-1] if self.messages else None`.
10. **Comprehension:** `to_api` builds a list with a loop and `append`, which is the classic use for a list comprehension: `return [{"role": m.role.value, "content": m.content} for m in self.messages]`.
11. **Order in `add`:** check the system-message rule *before* creating the `Message`. It reads as "validate, then build", and doesn't build an object only to throw it away.
12. **Stale `# TODO (M1)` comments** on `Message` and `Conversation`: remove them now that they're done.

### Re-review (2026-12-27): ✅ M1 done

**Checks:** tests 60/60 · ruff: clean · pyright: clean.

Fixed: the debug print, `from_api` wrong type vs missing key (it now delegates to `add`, so the rules live in one place), `last(5)`, line length, `cls()`, the role conversion in one helper, `[]` instead of `.get()`, stale TODOs.

Carried over (worth doing, not blocking):
- `_to_role` doesn't use `self`: make it a module-level function (or `@staticmethod`), and annotate the parameter (`value: object`). An unannotated parameter is silently `Any`, so pyright checks nothing inside it.
- `Message.__post_init__` still uses `type(self.role) is not Role`; use `isinstance` as `_to_role` does.
- Error messages: include the value with `!r` (`f"unknown role type: {type(value).__name__}"`, `f"missing key 'role' in {item!r}"`), so the reader knows which item failed.
- Idioms: `if self.messages` over `len(...) > 0`; a list comprehension in `to_api`.

## M2 · Protocols (2026-12-28)

**Checks:** tests 27/30 (3 new tests, see below) · ruff: 2 errors · pyright: clean.

Good: the Protocol with `def ...: ...` bodies, no inheritance, `list(replies)` as the copy, `self.calls` as an instance attribute holding `tuple(messages)` snapshots, recording only after the empty check, chunking with `range(0, len, chunk_size)` and `iter(chunks)`.

### Must fix

1. **`EchoClient.stream` doesn't match `complete`.** It loops over *every* user message and glues them together: with users `"first"` and `"second"`, `complete` says `"You said: second"` but `stream` says `"You said: firstsecond"`. The spec says the chunks join to *exactly* what `complete` returns. *New test: `test_echo_stream_matches_complete_with_several_user_messages`.*
2. **`EchoClient.stream` doesn't raise without a user message.** It returns `"You said: "`, while `complete` raises `ValueError`. *New test: `test_echo_stream_without_user_message`.*
3. **`EchoClient.complete` rejects a user message with empty content.** `""` is used as "not found", but `""` is also valid content, so `Message(Role.USER, "")` wrongly raises. Use `None` for "not found", or loop over `reversed(messages)` and `return` at the first user message. *New test: `test_echo_user_message_with_empty_content`.*
4. **ruff:** remove the unused `Tuple` import (it's also deprecated: lowercase `tuple` replaced it).

**The root cause of 1 and 2:** `stream` re-implements `complete`'s logic instead of using it. The whole method can be one line that calls `self.complete(messages)` and wraps the result in an iterator; then the two can never disagree, and the `ValueError` comes for free. The same idea fixed `from_api` in M1.

A side note on the current code: `iter("You said: hi")` iterates a **string**, which yields one *character* at a time. So the 2-character chunks you built are joined back together and then split into single characters. The chunking loop does nothing.

### Should fix

5. **`FakeClient.complete` and `stream` start with the same 4 lines** (check, record, pop). Move them into one private helper, e.g. `def _next_reply(self, messages) -> str`, as Hint 3 suggests.
6. **`self.replies` is internal state, so name it `self._replies`.** A public attribute tells callers they may read and change it. `calls` is public on purpose (tests inspect it); the script isn't.
7. **`message.role == "user"` → `message.role == Role.USER`.** It works because a `StrEnum` equals its value, but a typo in `"usr"` would silently never match, while `Role.USR` fails loudly.

### Nice to have

8. `f"{self.replies.pop(0)}"` → `self.replies.pop(0)`: it's already a `str`.
9. `if len(self.replies) == 0` → `if not self.replies` (the truthiness idiom from M1).
10. `raise ScriptExhausted` → `raise ScriptExhausted("no replies left")`. A message helps whoever reads the traceback.

### Re-review (2026-12-28): not done yet

**Checks:** tests 30/31 (1 new property test) · ruff: 2 errors (unchanged) · pyright: clean.

Fixed: `complete` with an empty user message (`None` as "not found"), `stream` raising without a user message.

Still open:
1. **`EchoClient.stream` still re-implements `complete`, and one case still disagrees.** With `[user "hi", user ""]`, `complete` returns `"You said: "` but `stream` raises, because an empty last message leaves `chunks` empty. Resetting `chunks` fixed the test you could see, but each patch to the copy finds a new edge. The fix that ends this for good is `return iter([self.complete(messages)])`. *New test: `test_echo_stream_always_joins_to_complete`, a Hypothesis property: for any conversation with a user message, stream joins to complete. When it fails, Hypothesis prints the smallest failing conversation it found.*
2. **ruff:** the unused `Tuple` import is still there. Run `uv run ruff check <project>` before asking for a Review; `--fix` removes it automatically.
3. Should-fix items 5–7 from the first M2 Review are untouched (the `_next_reply` helper, `_replies`, `Role.USER`).

### Re-review (2026-12-28): ✅ M2 done

**Checks:** tests 91/91 (M1 + M2) · ruff: clean · pyright: clean.

Fixed: `stream` now uses `None` for "no user message", so an empty last user message works and the property test passes; the `Tuple` import is gone.

Carried over (worth doing, not blocking):
- **`EchoClient.stream` still duplicates `complete`** (same loop, same error). It's correct now, but any future change to the rule must be made twice. `return iter([self.complete(messages)])` removes the copy.
- **Its chunking does nothing:** `iter("You said: ...")` iterates the *string*, one character at a time, so the 2-character chunks are joined and re-split into characters. If you want real chunks, build the full reply first, then chunk it as `FakeClient.stream` does. M3 (generators) is a good moment to redo both.
- From the first M2 Review: the `_next_reply` helper for `FakeClient`'s shared lines, `self._replies`, `Role.USER` instead of `"user"`, `raise ScriptExhausted("no replies left")`, and `if not self.replies`.
