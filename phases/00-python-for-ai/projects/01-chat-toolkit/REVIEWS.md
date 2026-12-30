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

## M3 · Generators (2026-12-28)

**Checks:** tests 44/45 (1 new test, see below) · ruff: clean · pyright: clean.

Good: the call-time checks in a normal function that returns a generator (`batched`, `chunk_text`), and the opposite for `read_jsonl`, where `open` stays inside the generator so a missing file fails on the first `next()`. Append-then-check in `batched`, so a batch never reads an extra item. The `try` wrapped around `json.loads` alone, with `raise ... from err`. `enumerate(f, start=1)` counting blank lines too. The yield-then-check stop rule in `chunk_text`.

### Must fix

1. **`read_jsonl` reads the file in the machine's default encoding, not UTF-8.** `open(path)` without `encoding=` uses the locale's encoding: UTF-8 on your laptop, but ASCII in many Docker images and cp1252 on Windows. There, `{"a": "café"}` raises `UnicodeDecodeError`. JSON Lines files are always UTF-8, so pass `encoding="utf-8"`. Running Python with `-X warn_default_encoding` flags every `open` that forgets it. *New test: `test_read_jsonl_decodes_utf8_whatever_the_default_encoding` runs your function in a fresh Python whose default is ASCII. The Instructions now say it too.*

### Should fix

2. **Error messages say where, but not what.** `ValueError("line 3")` leaves the reader guessing. Say what went wrong: `f"line {line_number}: not valid JSON ({err.msg})"` and `f"line {line_number}: expected a JSON object, got {type(obj).__name__}"`. Same for `"bad n value"` → `f"n must be >= 1, got {n}"`, and `"error in input values"`, which should name the argument that's wrong (three checks, three messages).
3. **Type the helpers and make them private.** `generate_items` and `chunk_it` have no return type, and `items = []` is a `list[Unknown]` to pyright, so nothing checks what they yield. Write `def _batches[T](iterable: Iterable[T], n: int) -> Iterator[list[T]]:` with `items: list[T] = []`, and `def _chunks(...) -> Iterator[str]:`. The leading `_` says "internal: call `batched`/`chunk_text` instead".
4. **`if len(items):` → `if items:`** (truthiness, as in M1 and M2).

### Optional, carried over from M2

5. **Redo the two `stream` methods as generators.** `FakeClient.stream` can `yield` each slice instead of building a list. `EchoClient.stream` can `yield self.complete(messages)` (or chunk that reply), which removes the duplicated loop for good. Watch out: a `yield` makes `stream` lazy, so `ScriptExhausted` and the `ValueError` move from the call to the first `next()`. The M2 Instructions allow both.

### Re-review (2026-12-29): ✅ M3 done

**Checks:** tests 136/136 (M1–M3) · ruff: clean · pyright: clean.

Fixed: `encoding="UTF-8"` in `read_jsonl` (the new test passes); the helpers are private and typed; `if items:`; a clearer `n` message. Optional item 5 done too: both `stream` methods are generators that reuse `complete`, so the "find the user message" and "pop a reply" rules each live in one place, and `EchoClient.stream` now yields real 2-character chunks.

Carried over (worth doing, not blocking):
- **The non-object message is wrong.** `[1, 2]` *is* valid JSON, so "not a valid JSON" misleads whoever debugs the file. Say `f"line {line_number}: expected a JSON object, got {type(obj).__name__}"`.
- **`chunk_text`'s message names no argument.** Three checks, three messages: `f"size must be >= 1, got {size}"`, and so on.
- **`items = []` is `list[Unknown]`** to pyright: write `items: list[T] = []` so it checks what you append.
- **Know the cost of a generator `stream`:** `FakeClient.stream(...)` now does nothing until iterated, so a stream that is created but never read doesn't record the call or use up a reply. That's allowed here, but it's the kind of laziness that surprises people in tests.
- From M2: `self._replies`, `Role.USER` instead of `"user"`, `raise ScriptExhausted("no replies left")`, `if not self.replies`, and `self.replies.pop(0)` without the f-string.

## M4 · Context managers (2026-12-29)

**Checks:** tests 39/40 (1 new test, see below) · ruff: 1 error · pyright: clean.

Good: `Timer` keeps the start time in a private `_start` and leaves `elapsed` as `None` until the block ends, so a start reading of `0.0` works. `atomic_write` checks `mode` before anything touches the disk, creates the temp file next to the target, passes `None` as the encoding in binary mode, closes before renaming, and re-raises with a bare `raise`. `save_conversation` reuses `to_api()` and `json.dumps`, and `load_conversation` is two lines built on your M3 `read_jsonl` and M1 `from_api`, so line numbers and every `Conversation` rule come for free.

### Must fix

1. **A failed rename leaves the temp file behind.** `tmp.close()` and `os.replace(...)` run *after* the `try`, so if the rename fails (for example `path` is an existing directory, or a permission error), nothing removes `tmpXXXX`. The Instructions say "in every case, no extra files are left". Move those two lines inside the `try`, right after the `yield`. The `except` you already have then cleans up for all three failures: the block, the close and the rename. *New test: `test_atomic_write_failed_replace_leaves_no_temp_file`. The reference solution had the same gap; the Instructions and Hints now say it explicitly.*
2. **ruff:** remove the unused `from json.encoder import encode_basestring` (`uv run ruff check --fix` does it).

### Should fix

3. **Type `Timer`.** `def __enter__(self) -> Timer:`, `def __exit__(self, exc_type, exc_val, exc_tb) -> None:`, and `self.elapsed: float | None = None` in `__init__`. Without them, `with Timer() as t:` gives `t` an unknown type in the editor, and `-> None` also documents "I never suppress exceptions".
4. **`if mode not in ("w", "wb"):`** reads as the rule itself, and `{mode!r}` in the message shows quotes, so an empty mode prints `''` instead of nothing.
5. **`for conv in conversation.to_api():`** iterates over messages, so name it `message`. `f.write(json.dumps(message) + "\n")` is one line without the intermediate f-string.

### Nice to know

6. **The saved file ends up readable only by you.** `NamedTemporaryFile` creates files with permissions `0o600` (private), and `os.replace` keeps the temp file's permissions, so a `chat.jsonl` that was `0o644` becomes `0o600` after a save. For chat logs that's arguably a feature. Tools that must keep the old permissions copy them across with `os.chmod` before renaming. Not required here.
7. **`load_conversation`'s errors from `Conversation` rules don't say which line** (e.g. an unknown role on line 7 says only what's wrong). The Instructions only require line numbers for invalid JSON, so this is fine, but real tools usually add them.

### Re-review (2026-12-30): not done yet

**Checks:** tests 176/176 (M1–M4) · ruff: 1 error · pyright: clean.

Fixed: close and rename moved inside the `try`, so a failed rename now removes the temp file (the new test passes); `Timer` typed; `mode not in (...)`; `message` and `json.dumps(message) + "\n"` in `save_conversation`.

Still open:
1. **ruff:** the unused `from json.encoder import encode_basestring` is still there. `uv run ruff check --fix <project>` removes it.
2. The error message still uses `{mode}`; `{mode!r}` makes an empty or whitespace mode visible.

### Re-review (2026-12-30): ✅ M4 done

**Checks:** tests 176/176 (M1–M4) · ruff: clean · pyright: clean.

Fixed: the unused import is gone, and the mode error uses `{mode!r}`.

Carried over (worth knowing, not blocking):
- Saving makes the file private (`0o600`), because the temp file's permissions survive the rename.
- `Conversation` rule errors from `load_conversation` don't name the line.
- `Timer._start` is first set in `__enter__`; declaring it in `__init__` (`self._start = 0.0`) keeps every attribute visible in one place.

## M5 · Chat (2026-12-30)

**Checks:** tests 24/25 (1 new test, see below) · ruff: 1 error · pyright: clean.

Good: `chat` calls the client *before* touching the conversation, so a failing client changes nothing, and returns the `Message` from `add`. `chat_stream` is a real generator: it yields each chunk as it arrives and only appends both messages after the loop, so laziness, a failing stream and an early `break` all leave the conversation unchanged without a single extra line. `send` and `resume` reuse `chat`, `save_conversation` and `load_conversation`, so all of Project 1 is connected.

### Must fix

1. **`ChatSession` is a dataclass with a hand-written `__init__`** (the same slip as M1's first Review). When a class defines `__init__` itself, `@dataclass` keeps it and doesn't generate one, so the field and the constructor now tell different stories: `dataclasses.fields(ChatSession)` says `conversation` has no default, while your `__init__` defaults it to `None`. Anything that reads the fields (serializers, other dataclass tools) sees the wrong one, and every new field has to be added in two places. Delete the `__init__` and write `conversation: Conversation = field(default_factory=Conversation)`. *New test: `test_session_conversation_default_is_on_the_field`. The Instructions now say to delete the starter's `__init__`.*
2. **ruff:** the copied Instructions comment above `ChatSession` is 294 characters long (E501). Delete it, and the `# TODO (M5)` comment on the class line.

### Should fix

3. **`return reply` at the end of `chat_stream`.** In a generator, `return x` doesn't hand `x` to the caller: it is stored in `StopIteration.value`, which a `for` loop ignores. Delete it. Also, name the list `chunks: list[str] = []`, since it holds chunks, not the reply.
4. **`resume` packs everything into one conditional expression.** Build the conversation first, then one `return cls(client, path, conversation)`. Even better, EAFP as in M1: `try: conversation = load_conversation(path)` / `except FileNotFoundError: conversation = Conversation()`. That also avoids the gap between checking `exists()` and opening the file.
5. **`chat` and `chat_stream` repeat the type check and the request** (`[*conversation.messages, Message(Role.USER, text)]`). A small private helper that checks `text` and returns the list keeps the two in step, the way `stream` reusing `complete` did in M3.
6. Small things: `msg` → `reply` in `send`, and the typo "expcted".

### Nice to know

7. **If saving fails, memory and disk disagree.** `send` adds both messages, then `save_conversation` raises (for example, the disk is full): the caller sees the error, but `self.conversation` already has the turn while the file doesn't. The Instructions only cover a failing *turn*, so this is fine here. A stricter version would work on a copy and only adopt it after the save succeeds.

### Re-review (2026-12-30): not done yet

**Checks:** tests 200/201 · ruff: 1 error · pyright: clean.

Fixed: `ChatSession` uses `field(default_factory=Conversation)` with the generated `__init__` (the new test passes); the copied comment is gone; `return` removed from `chat_stream` and the list renamed `chunks`; `reply` and the typo.

Declined: item 5 (a shared helper for `chat` and `chat_stream`). Fair call: it's two short lines, and keeping each function readable on its own is a reasonable trade-off.

Still open:
1. **`resume` re-raises `FileNotFoundError`** (`except FileNotFoundError: raise` behaves exactly like having no `try`), so a missing file crashes instead of starting an empty session (`test_session_resume_missing_file_starts_empty`). In the `except`, start with an empty `Conversation()` instead.
2. **ruff:** `Path` is no longer used, so remove its import.

### Re-review (2026-12-30): ✅ M5 done, Project 1 complete

**Checks:** tests 201/201 (M1–M5) · ruff: clean · pyright: clean.

Fixed: `resume` handles `FileNotFoundError` by starting from an empty conversation, while a corrupt file's `ValueError` still propagates; the unused `Path` import is gone.

Carried over (worth knowing, not blocking):
- `Conversation([])` → `Conversation()`: the field already defaults to an empty list.
- `chunks = []` → `chunks: list[str] = []`, so pyright checks what goes in.
- If `save_conversation` fails inside `send`, memory and disk disagree (Review item 7).
