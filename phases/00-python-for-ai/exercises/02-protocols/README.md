# 02 · Protocols

Code that uses a tokenizer shouldn't care which tokenizer it gets. Define the interface once and write two tokenizers that satisfy it without inheriting from anything.

## Concept

- A **`typing.Protocol`** describes an interface by its methods, much like a TypeScript `interface`. Any class with matching methods satisfies it. This is called *structural typing*: the class doesn't need to declare that it implements anything.
- `@typing.runtime_checkable` also lets `isinstance(obj, MyProtocol)` check, at runtime, that the methods exist.
- A tokenizer turns text into a list of integer ids (`encode`) and back (`decode`). The set of tokens it knows is its *vocabulary*.

Read: [`typing.Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol) and [PEP 544](https://peps.python.org/pep-0544/) (the "Rationale" section).

## Instructions

Implement in `solution.py`:

### `Tokenizer`
A **runtime-checkable `Protocol`** with two methods:
- `encode(self, text: str) -> list[int]`
- `decode(self, ids: list[int]) -> str`

### `CharTokenizer(vocab: str)`
One token per character.
- Character `vocab[i]` has id `i`.
- `vocab` with a repeated character raises `ValueError`. An empty `vocab` is allowed.
- `encode` raises `ValueError` for any character not in `vocab`. `encode("")` is `[]`.
- `decode` raises `ValueError` for any id outside `0 .. len(vocab) - 1`, including negative ids.
- `vocab_size` is a read-only property equal to `len(vocab)`.

### `WordTokenizer`
One token per whitespace-separated word.
- Build it with the classmethod `WordTokenizer.from_corpus(texts: Iterable[str]) -> WordTokenizer`.
  - The vocabulary is the distinct words of all texts, split on any run of whitespace (`str.split()` semantics), sorted in ascending order.
  - The sorted words get ids `1, 2, 3, ...`. Id `0` is reserved for unknown words.
- `encode` maps each word of the text to its id, or `0` if the word is unknown. Whitespace-only text encodes to `[]`.
- `decode` joins words with single spaces. Id `0` decodes to the string `"<unk>"`. Any other id outside the vocabulary raises `ValueError`.
- `vocab_size` is a read-only property counting the unknown token: number of distinct words + 1.

Neither `CharTokenizer` nor `WordTokenizer` may inherit from `Tokenizer`, but `isinstance(x, Tokenizer)` must be `True` for instances of both.

### `count_tokens(texts: Iterable[str], tokenizer: Tokenizer) -> int`
The total number of tokens over all texts.

### `longest(texts: Iterable[str], tokenizer: Tokenizer) -> str | None`
The text with the most tokens. On a tie, the earliest such text wins. Returns `None` if `texts` is empty.

`texts` may be any iterable (a list, a tuple, a generator), and may be iterated only once.

## Run

```sh
uv run pytest phases/00-python-for-ai/exercises/02-protocols
```
