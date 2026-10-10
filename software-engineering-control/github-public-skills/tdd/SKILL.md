---
name: tdd
description: "Test-first implementation using observed failing tests and independent expectations at agreed public interfaces."
---

# Test-driven development

Use the accepted context and `implement` delivery contract; do not start another
planning or execution coordinator. Read `tests.md` and `mocking.md` as needed.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and
interface vocabulary match the project's domain language, and respect ADRs in the
area you touch. If only a legacy `CONTEXT.md` exists, read it as the glossary and propose renaming it to `GLOSSARY.md`; never keep both.

1. Select an existing approved public interface and one observable requirement.
2. Write a focused test with an independently derived expected result. Run it
   and confirm it fails for the intended reason, not a broken test harness.
3. Implement the smallest behavior that makes that test pass. Repeat vertically.
4. Refactor only within authorized scope while tests stay green; run related
   checks and request independent review before reporting acceptance.

Tests should survive internal restructuring. Do not assert an implementation
against a copy of its own algorithm, replace real boundaries with tautological
mocks, or treat a passing mock as host integration. Unavailable execution means
an unexecuted test proposal, never a red/green result.

## Mutation-proof checks

A green run is evidence only after the test has been seen to fail for the right
reason. Record each command and its result line.

- **New or changed test:** before counting it green, run it against the old
  behaviour (the unfixed code) and against one deliberately mutated input, such
  as a dropped, renamed or altered value the test claims to guard. It must fail
  both times; a test that passes on either proves nothing.
- **Changed expectation:** when data or a requirement legitimately changes an
  expected value, replace it with an exact assertion of the new value and show
  that it fails against the old value. Never widen an assertion to accept either
  the old or the new value, and never loosen a tolerance, pattern or membership
  check to make a run green.
- **Selected test really ran:** when a run targets one named test, confirm that
  name appears on a result line. A selector that matches nothing can still exit 0.
- **Mutation really applied:** before testing a mutant, confirm the source bytes
  changed exactly once (substitution count and post-write content); restore the
  original afterwards and confirm it.
- **Baseline first:** report the unchanged baseline's command and result before
  any mutant. If the baseline is not green, score no mutants.
