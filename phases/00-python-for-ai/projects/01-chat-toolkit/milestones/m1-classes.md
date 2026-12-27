# M1 · Classes and dataclasses

Every LLM API takes a list of messages, each with a role (`system`, `user`, `assistant`) and some content. Here you model them as typed, validated values, so that a typo like `"usr"` fails loudly when the message is created instead of confusingly three calls later.

## Concept

Run every example below in IPython (`uv run ipython`; see "Running the examples" in the Phase README) and change things to see what breaks. The examples use music instead of chat, so they teach the tools without solving the Milestone.

### 1. A plain class

```python
class Song:
    def __init__(self, title: str, seconds: int) -> None:   # the constructor
        self.title = title          # `self` is TS's `this`, but you write it explicitly
        self.seconds = seconds

    def minutes(self) -> float:     # every method takes `self` as its first parameter
        return self.seconds / 60

s = Song("Blue in Green", 337)      # no `new` keyword
s.minutes()                         # 5.616...; Python passes `s` as `self` for you
s.title = "So What"                 # attributes are public and assignable by default
```

In TypeScript terms:

```ts
class Song {
  constructor(public title: string, public seconds: number) {}
  minutes(): number { return this.seconds / 60 }
}
```

### 2. Class body vs. instance attributes

There are two different places a name can live:

```python
class Counter:
    label = "clicks"            # class attribute: defined once, in the class body, shared

    def __init__(self) -> None:
        self.count = 0          # instance attribute: set on each object, inside a method

a, b = Counter(), Counter()
a.count += 1
a.count, b.count                # (1, 0): each instance has its own `count`
Counter.label                   # "clicks": readable on the class itself, no instance needed
Counter.count                   # AttributeError: `count` only exists on instances
```

`__init__` runs each time you create an instance. So anything that belongs to the *class itself*, and must exist before any instance does, goes in the class body. Enum members (section 5) and dataclass fields (section 4) are both written in the class body.

### 3. Dunder methods

Methods named `__like_this__` ("dunder" means "double underscore") hook into Python's syntax:

| You write | Python calls |
|---|---|
| `Song(...)` | `__init__` |
| `print(s)`, `repr(s)` | `__repr__` |
| `a == b` | `__eq__` |
| `len(x)` | `__len__` |
| `{s}`, `d[s]` (use in a set or as a dict key) | `__hash__` |

Without your own `__eq__`, `==` compares identity, like `===` on objects in TS: two `Song("x", 1)` objects are *not* equal.

```python
class Playlist:
    def __init__(self) -> None:
        self.songs: list[Song] = []

    def __len__(self) -> int:
        return len(self.songs)

len(Playlist())                 # 0
```

### 4. Dataclasses

For a class that mostly holds data, writing `__init__`, `__repr__` and `__eq__` by hand is boilerplate. `@dataclass` generates them from the fields you annotate in the class body:

```python
from dataclasses import dataclass, field

@dataclass
class Song:
    title: str                  # fields, in order, become __init__'s parameters
    seconds: int = 0            # a default value, like an optional constructor parameter

s = Song("So What")             # Song(title='So What', seconds=0): __repr__ is generated
s == Song("So What", 0)         # True: the generated __eq__ compares field values
```

Annotations are **not checked at runtime**. `Song(42, "oops")` works without complaint. Type hints are for pyright and for readers, so if you need to reject bad values you must check them yourself (see `__post_init__` below).

**`frozen=True`** makes every field read-only, like `readonly` on every field in TS:

```python
@dataclass(frozen=True)
class Song:
    title: str
    seconds: int

s = Song("So What", 545)
s.title = "x"                   # dataclasses.FrozenInstanceError
{s, Song("So What", 545)}       # a set with ONE element: frozen dataclasses are hashable,
                                # and equal instances have equal hashes
```

**`__post_init__`** is a method *you* define. The generated `__init__` calls it after the fields are set, which makes it the place to validate:

```python
@dataclass(frozen=True)
class Song:
    title: str
    seconds: int

    def __post_init__(self) -> None:
        if not isinstance(self.seconds, int):
            raise TypeError(f"seconds must be an int, got {type(self.seconds).__name__}")
        if self.seconds < 0:
            raise ValueError("seconds must be >= 0")

Song("x", -1)                   # ValueError
Song("x", "long")               # TypeError
```

Python's convention: a value of the **wrong type** raises `TypeError`; a value of the right type that is **not acceptable** raises `ValueError`.

**Mutable defaults.** `songs: list[Song] = []` is rejected with an error, because every instance would share that one list object. Use `field(default_factory=list)`, which calls `list()` to make a new list for each instance:

```python
@dataclass
class Playlist:
    name: str
    songs: list[Song] = field(default_factory=list)

    def __len__(self) -> int:   # ordinary methods and dunders work as in any class
        return len(self.songs)

    def total(self) -> int:
        return sum(song.seconds for song in self.songs)
```

### 5. Enums

An enum is a closed set of named values. The members are written **in the class body** (section 2), not in `__init__`:

```python
from enum import StrEnum

class Genre(StrEnum):
    JAZZ = "jazz"
    ROCK = "rock"

Genre.JAZZ                      # <Genre.JAZZ: 'jazz'>, a member
Genre("jazz")                   # look up a member by its value: Genre.JAZZ
Genre("polka")                  # ValueError: 'polka' is not a valid Genre
Genre["JAZZ"]                   # look up by name: Genre.JAZZ
list(Genre)                     # [<Genre.JAZZ: 'jazz'>, <Genre.ROCK: 'rock'>]
Genre.JAZZ is Genre("jazz")     # True: there is exactly one object per member
```

A `StrEnum` member **is also a `str`**:

```python
isinstance(Genre.JAZZ, str)     # True
Genre.JAZZ == "jazz"            # True
isinstance("jazz", Genre)       # False: a plain string is not a member
type(Genre.JAZZ) is str         # False: its type is Genre
Genre.JAZZ.value                # "jazz", a plain str
```

In TS terms it's like a string-literal union (`"jazz" | "rock"`), except that the members are real objects you can loop over and look up.

### 6. Checking types with `isinstance`

`isinstance(x, SomeClass)` is how Python code checks a type at runtime, like `instanceof` in TS, but it works for built-ins too. It also takes a tuple: `isinstance(x, (int, float))`. Because a `StrEnum` member is a `str`, check for the more specific type first when the order matters.

### 7. Class methods

```python
@dataclass
class Song:
    title: str
    seconds: int

    @classmethod
    def from_mmss(cls, title: str, mmss: str) -> "Song":
        minutes, seconds = mmss.split(":")
        return cls(title, int(minutes) * 60 + int(seconds))   # `cls` is the class: Song

Song.from_mmss("So What", "9:05")                             # called on the class
```

A classmethod receives the class (`cls`) instead of an instance. It is the idiomatic way to write alternative constructors, like a `static` factory method in TS. Calling `cls(...)` rather than `Song(...)` means subclasses get instances of themselves.

## Learn

- [Python tutorial: Classes](https://docs.python.org/3/tutorial/classes.html), sections 9.3 and 9.4: classes, `self`, `__init__`, class vs. instance variables.
- [Real Python: Data Classes in Python](https://realpython.com/python-data-classes/): the main read for this Milestone.
- [Enum HOWTO](https://docs.python.org/3/howto/enum.html), first section ("Enum Basics"), or [Real Python: Python's Enum](https://realpython.com/python-enum/).
- [Real Python: Instance, Class, and Static Methods Demystified](https://realpython.com/instance-class-and-static-methods-demystified/).

## Reference

[`dataclasses`](https://docs.python.org/3/library/dataclasses.html), [`enum`](https://docs.python.org/3/library/enum.html).

## Instructions

Implement in `chat_toolkit/models.py`.

### `Role`
A `StrEnum` with exactly these members: `SYSTEM = "system"`, `USER = "user"`, `ASSISTANT = "assistant"`.

### `Message`
A **frozen dataclass** with fields, in this order: `role: Role`, `content: str`.

- `role` must be a `Role` member. Anything else, including a plain string like `"user"`, raises `TypeError`.
- `content` that is not a `str` raises `TypeError`. Empty string content is allowed.
- Two messages with the same role and content are equal and have the same hash.
- Assigning to a field after construction raises `dataclasses.FrozenInstanceError`.

### `Conversation`
A (non-frozen) **dataclass** with one field: `messages: list[Message]`, defaulting to a new empty list for every instance.

- `len(conversation)` is the number of messages.
- `add(role, content) -> Message` creates a `Message`, appends it and returns it.
  - `role` may be a `Role` member or a string equal to a member's value (`"user"`). Either way, the stored message's `role` is the `Role` member.
  - An unknown role string raises `ValueError`. A role that is neither a `Role` nor a `str` raises `TypeError`. Content is validated as in `Message`.
  - A `SYSTEM` message may only be the first message. Adding one to a non-empty conversation raises `ValueError`.
  - When `add` raises, the conversation is unchanged.
- `last(role=None) -> Message | None` returns the most recent message, or the most recent message with that role when one is given (as a `Role` or a role string, with the same conversion rules as `add`). Returns `None` if there is none.
- `to_api() -> list[dict[str, str]]` returns `[{"role": "user", "content": "hi"}, ...]` in order: exactly the keys `"role"` and `"content"`. Role values are plain `str` with `type(...) is str`, not `Role` members.
- `Conversation.from_api(data)` is a **classmethod** that builds a conversation from that same list-of-dicts shape, applying all the rules of `add` (including the system-message rule). A dict missing `"role"` or `"content"` raises `ValueError`. Extra keys are ignored.

`Conversation.from_api(c.to_api()) == c` must hold for every valid conversation `c`.

## Run

```sh
uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m1_models.py
```

When it's green, ask for a Review.
