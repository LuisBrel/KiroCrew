# Playbook: math and statistics (procedural)

For `Course Type: procedural`: analysis, statistics, physics, any course examined by calculation.
Read [quality-rulebook.md](quality-rulebook.md) first; this file adds what a procedural course needs.
Imitate statistics 2.4 and 2.5 and math_analysis 1.3 ([golden-examples.md](golden-examples.md)).

## Teach in three layers

1. **The idea.** An ordinary-language definition, a small example, recognition cues and a quick check
   that needs no multi-step calculation (`summary`, `intuition`, `recognition`, `key_points`).
2. **The mechanic.** Every formula with its symbols, units and domain (`formulas[]` with `expression`,
   `meaning`, `symbols`, `verified_with`), the assumptions and the method choice (`method_selection`,
   `considerations`), and a `procedure` of `{step, action, write}` that shows one transformation per line.
3. **The exam sheet.** What to write, in order, on the paper: the procedure's `write` column and the
   method card's `sheet`.

Split distinct methods and teach the simplest variant first; say when each variant applies. Keep full
depth and the justified intermediate work; never compress to a fixed number of lines.

## Worked-example ladder

- Per procedural section: at least 1 easy, 2 medium and 3 hard worked examples (the validator
  enforces it). Hybrid courses use representative applications without a forced ladder; conceptual
  courses add worked examples only where they help.
- Each example: `question`, `knowns` (in `$..$`), `steps[{work, format, reason}]` with one
  transformation per line, `answer` with its unit, `verification`, `exam_plan`, `exam_tip`, and a
  unique `id`. `format: "math"` steps hold LaTeX without `$`.
- Each `reason` is the method mark a marker rewards: why this step is valid, where the value comes from.
- Hard examples translate the wording into variables first, list their `hidden_cues`, and vary the
  real difficulty: method choice, a sign or domain condition, reverse reasoning, two stages or mixed
  methods. Changing only the numbers does not create meaningful coverage.
- The full ladder and the complete solutions render inside the one guide, `Study_Guide.html`, beside
  the teaching. `Study_Guide.docx` is an older export that is not maintained: never build, target or
  check it. Separate component exports (a workbook) need an explicit user request.

## Method cards

One card per formula set and procedure in `input/<slug>/method_cards.json`:

- `when`: the recognition cue, in one or two lines.
- `steps`: the numbered method, the same order as the section's `procedure`.
- `checks`: what to check before boxing the answer (sign, unit, range, a substitution back).
- `pitfalls`: the common mistakes the sources warn about.
- `example`: `{title}` of a worked example in the contract (the tutor shows its full solution).
- `sheet`: the exam-sheet layout, one line per written line.

## Python-checked answers

- Every worked example whose answer has a number gets a check `{id, section, example, code, claims}`:
  `section` is the section title, `example` the worked-example title, and each claim `{var, text}`
  names a variable the code sets and the exact text the answer or a step shows.
- Use Python for arithmetic and numerical work, SymPy for algebra, limits, derivatives and integrals.
  Round in the code the way the answer rounds (`round(x, 1)`).
- Record the outputs: `python -B -m tools.method_cards build <slug> --write`, then
  `python aion.py course quality <slug>` must show `python_checks: pass`.
- Record the tool in `verified_with` (formulas) and `verification` (examples). Label unchecked work;
  never call it verified.

## Math rendering

- Inline math everywhere in prose uses `$...$`: questions, answers, knowns, key points, exam notes,
  table cells. Quantities with units too: `$20\ \text{m/s}$`.
- Display math lives in `expression` and `format: "math"` step `work`, as grouped LaTeX
  (`a_{n+1}`, `\frac{a}{b}`, `\sqrt{x}`); prose explanations stay outside the equation, in `meaning`
  or `reason`. In JSON every LaTeX backslash is escaped (`\\frac`).
- Programming steps use `format: code`; prose-only steps use `format: text`.
- Keep complex equations out of cramped tables; one transformation per line.

## Statistics specifics

- State the distribution, its parameters and the condition for using it before any number.
- Every probability answer says what it is the probability of, in words, beside the number.
- Tables of critical values the sources give are copied with their source; never invented.
