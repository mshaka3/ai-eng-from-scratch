# AI From Scratch

A personal, test-verified curriculum for learning AI engineering by building: a compact from-scratch foundation, then a heavy focus on building applications on top of foundation models.

## Language

**Phase**:
One topic of the curriculum, worked through in order and built only when the previous one is done. Contains **Exercises**, one or more **Projects**, or both, plus a **Reading List**.
_Avoid_: Topic, module, chapter, lesson

**Phase Brief**:
The proposal for a **Phase**, reviewed and approved before it is built: goals, **Reading List**, **Build Sources**, calibration questions and the planned **Exercises** and **Project**.
_Avoid_: Plan, syllabus, outline

**Exercise**:
A small, self-contained coding task inside a **Phase** whose correctness is decided entirely by its tests.
_Avoid_: Problem, task, kata

**Project**:
A larger build inside a **Phase**, made of several connected parts, that is verified by tests as a whole.
_Avoid_: Capstone (except for the final one), app

**Milestone**:
One step of a **Project**: a short lesson, **Instructions** for the next piece of the Project, and tests for that piece. Earlier Milestones' tests keep passing as the Project grows.
_Avoid_: Step, stage, part, lesson

**Review**:
The check after a **Milestone** passes its tests: tests, ruff and pyright are run, then the code is read for mistakes the tests can't catch. Findings are recorded in the **Project**'s `REVIEWS.md`.
_Avoid_: Code review (when meaning this), feedback, grading

**Mutant**:
A plausible wrong solution that an **Exercise**'s or **Project**'s tests must reject; used to prove the tests are trustworthy, never kept in the repo.
_Avoid_: Bad solution, negative example

**Reading List**:
The well-known resources (book chapters, papers, videos) to read before or during a **Phase**.
_Avoid_: Resources, references

**Build Sources**:
The resources the curriculum author draws on to design a **Phase**'s **Exercises** and **Projects**; reviewed together with the **Reading List** before the **Phase** is built.
_Avoid_: References, materials

**Instructions**:
The statement of what an **Exercise** or **Project** must do: interface, behavior and constraints, with no hint at how to solve it.
_Avoid_: Spec, prompt, description

**Hints**:
Progressive help kept apart from the **Instructions**, opened only when stuck.
_Avoid_: Tips, solution notes

**Reference Repo**:
`rohitg00/ai-engineering-from-scratch`, used as a topic checklist and source of ideas, not as the curriculum itself.
_Avoid_: Source repo, upstream
