# Phase 0 · Python for AI Engineers

## Goals

By the end of this Phase you can write idiomatic, typed Python the way AI codebases use it:

- classes, dataclasses, enums and Protocols for typed data models and interfaces
- lazy data pipelines (iterators and generators)
- decorators (retries with backoff, caching) and context managers (timing, atomic file writes)
- concurrent I/O with `asyncio` (bounded fan-out, timeouts, fallbacks)
- vectorized NumPy: shapes and broadcasting, pairwise similarity, masking and fancy indexing

You also learn to read pytest and Hypothesis tests fluently, and to keep pyright happy. Every later Phase depends on that.

## Calibration

The calibration answers set this Phase's depth: Python classes, dataclasses, generators, broadcasting, Protocols, decorators with arguments and asyncio are all new. So the Phase is **project-based**, and each Project is split into small **Milestones**. Each Milestone teaches one idea right before you need it, and gets a **Review** before you move on.

This Phase is a trial of the project-based format. If it works, later Phases will use it too.

## How a Milestone works

1. Open the Milestone file, e.g. `projects/01-chat-toolkit/milestones/m1-classes.md`. Read the **Concept** section and run its examples in IPython (see [Running the examples](#running-the-examples)). Then read the tutorials under **Learn**. **Reference** is API documentation, for looking things up while you work.
2. Read the **Instructions** and run that Milestone's tests. They fail at first:
   `uv run pytest phases/00-python-for-ai/projects/01-chat-toolkit/tests/test_m1_models.py`
3. Write the code in the Project's package (e.g. `chat_toolkit/models.py`) until the tests pass. To stop at the first failure, add `-x`. To run one test, add `-k name`.
4. Stuck? Open the Milestone's hints file one hint at a time, or ask.
5. When it's green, ask for a **Review** (for example, "review P1 M1"). The Review:
   - runs the tests for this and all earlier Milestones
   - runs `uv run ruff check <project>` and `uv run pyright <project>/<package>`
   - reads your code for what tests can't catch: unidiomatic Python, wrong or missing types, bugs that pass by accident, edge cases, naming
   - appends the findings to the Project's `REVIEWS.md`.

   Fix the findings, then commit and start the next Milestone.

Every Milestone's code stays in the Project, so the earlier tests must keep passing as the code grows.

## Reading a failing test

Every failure shows two things: a line starting with `>` (the test's code, i.e. what was called and what was expected) and lines starting with `E` (what actually happened). Read the `>` line first. Tests are written `assert <your result> == <expected>`, so **left is yours, right is expected**. There are three kinds:

**1. Wrong value**

```
>       assert "".join(client.stream(history)) == "You said: second"
E       AssertionError: assert 'You said: firstsecond' == 'You said: second'
E         - You said: second          <- "-" is expected
E         + You said: firstsecond     <- "+" is what your code produced
```

**2. No exception where one was expected**

```
>       with pytest.raises(ValueError):
E       Failed: DID NOT RAISE ValueError
```

The code inside that `with` block should have raised `ValueError` but finished normally. Open the test file at the line number shown to see the call.

**3. An exception where a value was expected**

```
>       assert client.complete(history) == "You said: "
...
>           raise ValueError("no user message")      <- the line in YOUR code that raised
E           ValueError: no user message
```

pytest also prints the arguments your function received, so you can see the exact input that hit the bug.

If the `>` line isn't enough, open the test: its name describes the rule (`test_echo_stream_without_user_message`). Useful flags: `-x` stops at the first failure, `-vv` shows full values instead of shortened ones, `--tb=short` hides your code and shows only the test line.

## Running the examples

Use IPython, not the plain `python` shell. The plain shell treats a blank line inside a pasted class or function as the end of the block, so pasted examples fail with `IndentationError`.

```sh
uv run ipython --InteractiveShell.ast_node_interactivity=all
```

The flag makes IPython show the value of *every* line in a pasted block, not just the last one, so you see each result the example's comments describe. To save typing it, add `alias py='uv run ipython --InteractiveShell.ast_node_interactivity=all'` to your `~/.zshrc`.

- **Paste** a whole example block and press Enter. IPython runs it as one unit.
- If pasting still misbehaves in your terminal, type `%cpaste`, press Enter, paste, then type `--` on its own line and press Enter.
- An example line commented with an error (like `# ValueError`) is *supposed* to raise. When it does, the lines after it in that block don't run, so paste those next.
- `Song?` shows help for any name. Press Tab to autocomplete attributes.

## Reading List

| When | Resource | Free? |
|---|---|---|
| Before | pytest: [Get Started](https://docs.pytest.org/en/stable/getting-started.html), [How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | ✅ |
| Before | Hypothesis: [Quickstart](https://hypothesis.readthedocs.io/en/latest/quickstart.html) | ✅ |
| During | Each Milestone's **Learn** list: the [Python tutorial](https://docs.python.org/3/tutorial/), Real Python articles, the [*Python Data Science Handbook*](https://jakevdp.github.io/PythonDataScienceHandbook/) ch. 2 and Nicolas Rougier's [*From Python to NumPy*](https://www.labri.fr/perso/nrougier/from-python-to-numpy/) | ✅ |
| During | Luciano Ramalho, *Fluent Python* (2nd ed.), ch. 5, 8, 9, 13, 17, 18, 19–21 | ❌ optional |

## Build Sources

The NumPy docs, Rougier, VanderPlas, the Python tutorial and `typing`/`asyncio`/`contextlib` docs, Real Python, and the Reference Repo's Phase 00 and `practice/` folder. All free.

## Projects

Work in order.

| # | Project | You build | Milestones |
|---|---|---|---|
| P1 | [Chat toolkit](projects/01-chat-toolkit) | The data layer of an LLM app: typed messages, a client interface, streaming, safe saving | 5 |
| P2 | [Batch runner](projects/02-batch-runner) | Calling a flaky LLM API at scale: retries, caching, bounded concurrency, timeouts, fallbacks | 4 |
| P3 | [Vector search](projects/03-vector-search) | The core of RAG in NumPy: embeddings, cosine similarity, top-k, masked pooling | 4 |

The Phase is done when `uv run pytest phases/00-python-for-ai` is all green and every Milestone has had its Review.
