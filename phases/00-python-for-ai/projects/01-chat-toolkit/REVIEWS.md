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
