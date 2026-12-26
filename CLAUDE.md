# CLAUDE.md

A personal AI-engineering curriculum the learner works through by solving test-verified Exercises and Projects. Read `README.md` (process, layout, roadmap) and `GLOSSARY.md` (vocabulary) first; use the glossary's terms.

## Learner

Strong TypeScript developer; comfortable but not production-level in Python. Did math courses (linear algebra, calculus) and needs refreshers, not re-teaching. Basic PyTorch, has implemented papers. Has watched Karpathy's Zero to Hero and is reading Chip Huyen's *AI Engineering*. No local GPU (rent for GPU Phases). About 6 hours a day.

## Building a Phase

1. Never build more than one Phase at a time, and never start one before the previous is done.
2. Present a **Phase Brief** first and wait for approval: goals, Reading List (exact chapters, marked before/during), Build Sources (each marked free or "learner must provide" — the learner can supply non-free books), 3–5 calibration questions, planned Exercises/Project as titles + one-line goals. Tune depth to the calibration answers.
3. Prefer Exercises and Projects over prose: every topic, including conceptual ones, gets something testable (e.g. "predict and assert" Exercises).
4. Per Exercise: `README.md` (Instructions: interface, behaviour, constraints, no hint at the approach), `hints.md` (progressive, kept separate), `solution.py` starter (typed signatures raising `NotImplementedError`), `test_solution.py`.
5. Tests: layered basic → edge cases → Hypothesis properties. Enforce every stated constraint (banned imports, no loops, performance) in the tests. Offline and deterministic by default; real APIs only under `@pytest.mark.live`.
6. Validate tests per ADR 0001: reference solution passes, every Mutant fails. Do this in the scratchpad; never commit solutions or Mutants.
7. Record the approved Brief in the Phase's `README.md` and update the roadmap table in the root `README.md`.

## Test conventions

- Tests load the sibling starter with `testkit.load_solution(__file__)` (every Exercise has its own `solution.py`; names would collide otherwise). `testkit` also has `assert_no_loops(func)` and `assert_not_imported(module, names)` for enforcing constraints.
- Validating: copy the Exercise dir to a temp dir, drop the reference (or a Mutant) in as `solution.py`, run `uv run --project <repo> pytest -c <repo>/pyproject.toml <tmpdir>`. The untouched starter must fail too.
- The starter must never break collection: don't touch solution attributes at import time (e.g. in `parametrize` lists); resolve them inside the test.
- Don't assert `pytest.raises(RuntimeError)` against code the learner writes: the starter's `NotImplementedError` is a `RuntimeError` and passes by accident. Use a custom exception.
- A Mutant that is actually a correct alternative (equivalent Mutant) is dropped, not "fixed" by over-constraining the tests.
