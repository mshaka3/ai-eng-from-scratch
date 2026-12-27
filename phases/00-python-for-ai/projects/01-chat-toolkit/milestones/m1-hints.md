# Hints · M1 Classes and dataclasses

Open one hint at a time.

<details><summary>Hint 1: where the enum members go</summary>

Enum members are class attributes: one line each, directly in the class body, `NAME = "value"`. An enum needs no `__init__` at all.
</details>

<details><summary>Hint 2: turning the starter classes into dataclasses</summary>

Delete the hand-written `__init__` methods; `@dataclass` generates them from the annotated fields. Keep your own methods (`__len__`, `add`, ...) in the class body below the fields.
</details>

<details><summary>Hint 3: the default list</summary>

`messages: list[Message] = []` is rejected by dataclasses, and for good reason: every instance would share one list. Look up `dataclasses.field(default_factory=...)`.
</details>

<details><summary>Hint 4: converting the role in <code>add</code> and <code>last</code></summary>

`Role("user")` looks a member up by value and raises `ValueError` for unknown values. Check the type with `isinstance` before you look it up, and since both `add` and `last` need the conversion, put it in one small helper function.
</details>

<details><summary>Hint 5: <code>to_api</code> returns <code>Role</code> members</summary>

A `StrEnum` member *is* a `str`, but `type(member) is str` is false. `.value` gives you the plain string.
</details>

<details><summary>Hint 6: the system-message rule in <code>from_api</code></summary>

If `from_api` builds the conversation by calling `add` for every item, it gets the system rule and the validation for free. Create the empty conversation with `cls()`.
</details>
