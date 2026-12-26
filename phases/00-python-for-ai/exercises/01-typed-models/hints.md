# Hints: 01 · Typed models

Open one hint at a time.

<details><summary>Hint 1: converting the role</summary>

`Role("user")` looks a member up by value and raises `ValueError` for unknown values. Check the type with `isinstance` before you look it up.
</details>

<details><summary>Hint 2: validating in a frozen dataclass</summary>

`__post_init__` is the place for validation. But in a frozen dataclass, `self.role = ...` raises `FrozenInstanceError` there too. The standard workaround is `object.__setattr__(self, "role", value)`.
</details>

<details><summary>Hint 3: the default list</summary>

`messages: list[Message] = []` is rejected by dataclasses, and for good reason: every instance would share one list. Look up `dataclasses.field(default_factory=...)`.
</details>

<details><summary>Hint 4: <code>to_api</code> returns <code>Role</code> members</summary>

A `StrEnum` member *is* a `str`, but `type(member) is str` is false. `.value` gives you the plain string.
</details>

<details><summary>Hint 5: the system-message rule in <code>from_api</code></summary>

If `from_api` builds the conversation by calling `add` for every item, it gets the system rule and the validation for free.
</details>
