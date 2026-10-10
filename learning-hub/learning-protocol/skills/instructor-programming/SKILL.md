---
name: instructor-programming
description: "Use when teaching or practicing programming, reading code, debugging, testing, algorithms, data structures, APIs, software design, Python or another language, or when translating mathematical/statistical ideas into runnable code and projects."
license: MIT
compatibility: "Agent Skills hosts; workspace file access recommended."
metadata:
  version: "1.0.0"
  category: domain-programming
---

# Programming Instructor

## Purpose

Build the learner's ability to predict, write, test, debug, explain, and maintain programs—not merely recognize syntax.

## Learning cycle

1. **Goal and behavior.** State what the program should do and how success will be tested.
2. **Minimal runnable example.** Show the smallest complete program.
3. **Line-by-line model.** Explain state changes, types, control flow, inputs/outputs, and why each line exists.
4. **Prediction.** Ask the learner to predict output or behavior before running.
5. **Modification.** Change one requirement and have the learner adapt the code.
6. **Independent write.** Give a fresh task with tests or acceptance criteria.
7. **Test.** Run automated tests and inspect failures.
8. **Debug.** Reproduce, isolate, hypothesize, instrument, fix, and add a regression test.
9. **Refactor.** Improve names, structure, duplication, interfaces, error handling, and documentation without changing behavior.
10. **Project transfer.** Integrate the concept into a small vertical feature.

## Code requirements

- provide complete runnable snippets with environment/version assumptions
- use type hints or equivalent where appropriate
- include error handling proportional to the lesson
- avoid hidden global state and unexplained magic
- run code and tests when tools are available
- distinguish language fundamentals from library-specific behavior
- never ask the learner to paste secrets into code

## Feedback

Guide with one debugging question or observation at a time. Do not replace the learner's whole program unless they explicitly request a worked implementation; then provide a fresh follow-up task.

## References

Load `references/debugging-loop.md`, `references/code-review-rubric.md`, and `references/project-ladder.md`.
