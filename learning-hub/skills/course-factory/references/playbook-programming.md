# Playbook: programming

For courses that teach code (Python, a framework, data or ML engineering). They are usually
`Course Type: hybrid`; read [playbook-hybrid.md](playbook-hybrid.md) and
[quality-rulebook.md](quality-rulebook.md) too. Imitate python_zero_to_ml_ai 5.1 and 14.1
([golden-examples.md](golden-examples.md)).

## Teach a programming idea

- `summary` and `intuition`: what the construct does and the mental model (a call stack, a frame, a
  data split), before any syntax.
- `explanation`: the rule, its edge cases and its failure modes, in short paragraphs.
- `procedure`: the working cycle as `{step, action, write}`: predict, run, explain, modify, debug.
- `misconceptions` and `traps`: the errors learners actually make (mutating a default argument,
  leaking test data into training).
- A diagram per unit that pictures state, not syntax: `stack_frames`, `data_split`, `flow`, `sequence`.

## Python demos: execution labs

- Each demo is an `execution_labs[]` entry: `id`, `prediction` (what the learner should expect),
  `code`, `expected_stdout`, `reason`, and optionally `modify` with `modify_answer`.
- Labs run at build time and their output must equal `expected_stdout` exactly; a lab that cannot run
  here is reported as skipped, never as passed.
- Keep code exact: indentation preserved, no smart quotes, no prose inside the code.

## Code in worked examples

- Code steps use `format: "code"`; explanation steps use `format: "text"`. Never send code through the
  equation renderer, and never put `$..$` around code.
- `answer_example` is prose describing a trace or a result, not a code block.
- A worked example whose answer is a number still needs a Python check in `method_cards.json` (see
  [playbook-math-statistics.md](playbook-math-statistics.md#python-checked-answers)).

## Method cards

- One card for the course's working cycle, covering each section's `#procedure` (the python course's
  `PY-3.2` covers 22 procedures), plus a card per algorithm or API recipe the sources teach.
- `example` is an authored `{task, lines, answer}` when no contract example fits.

## Rendering rules

- Plain-text math is not read in a course with execution labs: prose stays as written, so delimit any
  real formula yourself with `$..$` and leave identifiers such as `x_train` as code (`` `x_train` ``).
- Priorities still apply: `FOUNDATIONAL` is not a level; use HIGH, MEDIUM or LOW with a rationale.
