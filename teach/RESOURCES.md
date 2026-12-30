# Python for AI engineering: Resources

## Knowledge

- [Python docs: `contextlib.contextmanager`](https://docs.python.org/3/library/contextlib.html#contextlib.contextmanager)
  Primary source for generator-based context managers: setup before `yield`, cleanup after, exceptions re-raised at the `yield`. Use for: M4 `atomic_write`.
- [Python docs: the `with` statement](https://docs.python.org/3/reference/compound_stmts.html#the-with-statement)
  The exact expansion of `with` into `__enter__`/`__exit__` calls. Use for: class-based context managers (`Timer`).
- [Python docs: `os.replace`](https://docs.python.org/3/library/os.html#os.replace)
  Renames a file over an existing one; on POSIX the rename is atomic. Use for: atomic writes.
- [Python docs: `tempfile.NamedTemporaryFile`](https://docs.python.org/3/library/tempfile.html#tempfile.NamedTemporaryFile)
  Creates a uniquely named file; `dir=` picks the folder, `delete=False` keeps it after closing. Use for: atomic writes.
- [Python docs: Functional Programming HOWTO, "Generators"](https://docs.python.org/3/howto/functional.html#generators)
  Tutorial-style explanation of `yield` and pausing. Use for: anything generator-related (M3, `@contextmanager`).
- *Fluent Python*, 2nd ed., Luciano Ramalho, ch. 17 (iterators, generators) and ch. 18 (`with`, `match`, `else` blocks). Learner must provide. Use for: depth on both.

## Wisdom (Communities)

- [discuss.python.org](https://discuss.python.org/) (the "Python Help" category)
  The official, moderated Python forum. Use for: "is this idiomatic?" questions and code critique.

## Gaps

- No verified tutorial (non-reference) on atomic file writes yet; the lesson builds the explanation from the docs above plus experiments run on the learner's Python 3.12.
