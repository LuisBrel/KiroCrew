# Method cards: step-by-step solutions on request

Use this when the learner asks how to solve a task, wants a procedure or formula broken down,
asks "how do I write this on the exam?", or wants a worked solution with the numbers checked.

Every procedural lesson of math analysis, statistics, computer vision and Python, and every
grammar lesson of the German programme, has a **method card** in its guide (study mode shows it
after the lesson's step table, before its first formula, or before its first paradigm table).
The card text is authored (label `authored-R15`) and lives next to the course contract in
`learning-protocol/input/<course>/method_cards.json`; it never changes the contract.

## Reproduce a card in chat

Keep this order and these headings, so the chat answer matches the guide the learner reads:

1. **When to use it**: the clue words in the task that select this method.
2. **Formula** (or **Pattern** for grammar): each displayed formula in its own `\[...\]` block.
3. **Steps**: a numbered list, one operation per step.
4. **Checks before you box the answer**: what to verify (units, conditions, back-substitution).
5. **Pitfalls**: the mistakes that cost marks, each with its fix.
6. **Worked example**: the question, then one line per step (`\[...\]` for maths), then the
   answer. Ask the learner to try first; reveal one step at a time when they want hints.
7. **Python check**: the card's code in a ```` ```python ```` fence and the output recorded when
   the guide was built. Say "recorded at build time"; never say you ran it.
8. **On the exam sheet**: the numbered lines the learner writes on paper, in order.

If you can run commands in `learning-protocol` (the course-bound tools may not allow it), this
prints the whole card in exactly that form:

```
python -B -m tools.method_cards show <course> <lesson number or card id>
```

Course slugs: `math_analysis`, `statistics`, `introduction_to_computer_vision`,
`python_zero_to_ml_ai`, `german_a1_b2_researched` (also used by `german_a1` ... `german_b2`).

## Exam-sheet layouts

- **Calculation (maths, statistics, CV):** Given (symbols and values, with units) → formula in
  symbols → condition check (e.g. $|q|<1$, independence, support) → substitution on a new line →
  simplification → boxed result with units → one-sentence interpretation.
- **Proof or classification:** claim → method named → one transformation per line → condition
  revisited → conclusion sentence.
- **Programming:** prediction with one reason → trace table → actual output → explanation of any
  difference → one changed condition → minimal failing case and fix.
- **German grammar:** the pattern (slots: subject, finite verb in position 2, middle field, verb
  at the end) → choose case/form for each slot → full sentence → check verb position, case and
  agreement.

## New numbers: verify before you present them

When you change the numbers of an example (changed-context practice), write the solution with
the same card structure. If you can run commands, verify every number you will show:

1. Write a short Python file. Only `math`, `fractions`, `decimal`, `statistics`, `itertools`,
   `functools`, `operator`, `collections`, `random`, `cmath`, `sympy` and `numpy` may be
   imported. No files, no network, no `open`, `eval` or `exec`. Store each result in a
   variable.
2. Run it with the number exactly as you will write it in the answer:

   ```
   python -B -m tools.method_cards run --code-file check.py --claim S=4/3 --claim P=0.4231 --shown 'The sum is $4/3$; P is about 0.4231.'
   ```

   Keep the single quotes: a shell expands `$4` inside double quotes.

3. `MATCH` on every line, and no `NOT SHOWN` line, means the number agrees with the computation
   and appears in your answer. A decimal claim matches when the computed value rounds to it.
   Expressions such as `4x^3-6x` or `\frac{x+5}{3}` are compared symbolically.
4. On `MISMATCH`, do not present that number. Find the error, fix the solution, and run again.

If you cannot run commands, say plainly that the new numbers are **not checked**. You may still
quote the card's own recorded check, which was computed when the guide was built.

## Boundaries

- A recorded check shows that the card's numbers agree with a computation. It is not evidence
  that the learner has mastered anything; record learner evidence only through the course tools.
- Code never runs in the browser or in the guide. Checks run when the guide is built
  (`python -B -m tools.method_cards build <course> --write`). A guide whose numbers disagree with
  their checks fails to build.
- German cards carry no Python checks. Verify German forms against the lesson's paradigm tables,
  not from memory.
