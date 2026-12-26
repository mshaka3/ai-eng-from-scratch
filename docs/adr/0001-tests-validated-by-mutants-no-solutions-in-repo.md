# Tests are validated by Mutants; no solutions live in the repo

The tests are the only judge of a solution, so they must be trustworthy. Before an Exercise or Project is committed, its tests are run against a reference solution (must pass) and against several Mutants, plausible wrong solutions such as an off-by-one or a numerically unstable softmax (each must fail). The reference solution and Mutants are written and run in scratch space outside the repo and then discarded, because a solution within arm's reach gets peeked at. When stuck, the learner opens `hints.md` or asks for a review instead.

## Consequences

- Changing a test later means regenerating a reference solution and Mutants to re-validate it.
- Tests never hit paid or network services by default: LLM-dependent code takes an injectable client and is tested with fakes or recorded responses; real-API tests are marked `live` and opt-in. Training code is tested on behaviour (loss drops when overfitting a tiny batch, gradients match finite differences, shapes), seeded, never on exact numbers.
