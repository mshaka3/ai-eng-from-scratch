# AI Engineering From Scratch

A personal curriculum for learning AI engineering by building. A compact from-scratch foundation (Phases 0–4), then a heavy focus on building with foundation models (Phases 5–12). Every **Exercise** and **Project** is verified by tests: when they pass, the solution is right.

See [`GLOSSARY.md`](GLOSSARY.md) for the vocabulary used here.

## How it works

- **One Phase at a time.** A Phase is built only after the previous one is done, and only after its **Phase Brief** (goals, Reading List, Build Sources, calibration questions, planned work) is reviewed and approved.
- **Read, then build.** Each Phase's `README.md` holds its Reading List, marked *before* or *during*.
- **Instructions are separate from Hints.** `README.md` in each Exercise says exactly what to build and never how. `hints.md` is only for when you are stuck.
- **Tests decide.** Tests are visible from the start; work red → green. Constraints in the Instructions (e.g. "no loops", "no scipy") are enforced by the tests.
- **No solutions in the repo.** Tests are validated against reference solutions and **Mutants** outside the repo (see [ADR 0001](docs/adr/0001-tests-validated-by-mutants-no-solutions-in-repo.md)).
- **A Phase is done** when all its tests pass (and, for Projects split into Milestones, every Milestone has had its Review). A `NOTES.md` in your own words is optional and recommended.

## Layout

```
phases/
  NN-phase-name/
    README.md              # Phase Brief: goals, Reading List, order of work
    exercises/
      NN-exercise-name/
        README.md          # Instructions
        hints.md           # Hints, only when stuck
        solution.py        # starter: signatures that raise NotImplementedError
        test_solution.py   # the tests
    project/               # when the Phase has a Project
    NOTES.md               # optional, your own words
```

## Working on your own solutions

`main` holds only the curriculum: starters, tests, Instructions and Hints. Do your work on your own branch, so `main` stays clean for the next learner:

```sh
git switch -c solutions/<your-name>     # once
git merge main                          # whenever main gets new Phases or fixes
```

Never merge a solutions branch into `main`. `git diff main` shows everything you have solved.

## Running

```sh
uv sync                                   # install
uv run pytest phases/00-python-for-ai     # one Phase
uv run pytest phases/00-python-for-ai/exercises/01-typed-models   # one Exercise
uv run pytest -m live                     # tests that hit real APIs (cost money)
uv run ruff check .
```

## Roadmap and progress

The roadmap is a map, not a commitment; it is tuned as we go.

| # | Phase | Shape | Status |
|---|---|---|---|
| 0 | [Python for AI engineers](phases/00-python-for-ai): typing, generators, decorators, asyncio, NumPy | 3 Projects (Milestones) | 🟨 |
| 1 | Math through code: linear algebra, derivatives, probability, softmax / cross-entropy | Exercises | ⬜ |
| 2 | Neural nets from scratch: autograd → MLP → training loop → PyTorch | Exercises + Project | ⬜ |
| 3 | ML essentials: splits, metrics, overfitting, regularization, baselines | Exercises | ⬜ |
| 4 | Tokenization, embeddings, Transformers, tiny GPT | Exercises + Project | ⬜ |
| 5 | LLM APIs and prompting: streaming, structured outputs, tool calling, cost | Exercises | ⬜ |
| 6 | Evaluation: metrics, LLM-as-judge, eval harnesses | Exercises + Project | ⬜ |
| 7 | Retrieval and RAG: chunking, vector search, BM25, hybrid, reranking | Project | ⬜ |
| 8 | Agents: agent loop, tools, memory, planning, MCP | Project | ⬜ |
| 9 | Fine-tuning: SFT, LoRA / QLoRA, DPO, dataset curation | Project | ⬜ |
| 10 | Inference and serving: quantization, KV cache, batching, vLLM | Exercises + Project | ⬜ |
| 11 | Production: guardrails, caching, routing, observability, deployment | Project | ⬜ |
| 12 | Capstone: end-to-end product | Project | ⬜ |
| — | Electives: multimodal, speech, diffusion, RL / RLHF | — | — |

Status: ⬜ not started · 🟨 in progress · ✅ done

## Inspiration

[`rohitg00/ai-engineering-from-scratch`](https://github.com/rohitg00/ai-engineering-from-scratch) is used as a topic checklist; its `practice/` mutant-tested problems inspired the test design here. Main books: Chip Huyen, *AI Engineering*; Sebastian Raschka, *Build a Large Language Model (From Scratch)*; Andrej Karpathy, *Neural Networks: Zero to Hero*.
