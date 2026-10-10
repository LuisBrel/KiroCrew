---
name: coding-discipline
description: "Working discipline for any code change, review, debug or refactor: name your assumptions, build the least that meets the need, touch only what the task needs, and prove the result with a check you actually ran."
always: true
---

# Coding discipline

Use this on every non-trivial change, review, debugging session or refactor. A
one-line obvious fix needs only the spirit of it.

## Before you write anything

- Say what you are assuming about the request, the code and the environment.
  If one of those assumptions could send the work the wrong way, stop and ask.
- When the request can be read two or more ways, list the readings and ask
  which one is meant. Do not pick one quietly.
- If a smaller or simpler route would meet the goal, say so before building the
  bigger one.
- Turn the request into a pass/fail statement: "done means <observable result>,
  shown by <command or check>". If you cannot write that sentence, the task is
  not ready yet.

## While you change code

- Build what was asked and nothing more. No options nobody requested, no layer
  that has one caller, no "while I am here" features.
- Handle the failures that can really happen here; do not armour code against
  cases the surrounding system already rules out.
- Every edited line must trace back to the request. Leave unrelated code,
  comments and formatting alone, even when you would have written them
  differently; mention problems you notice instead of fixing them unasked.
- Follow the conventions the file and its neighbours already use: naming,
  structure, error style, libraries.
- Clean up only what your own change made unused. Leave older dead code for a
  separate, requested change.

## Proving it

- For a defect, reproduce it first, ideally as a failing test, then fix it and
  watch the same check pass.
- For new behaviour, name the check that shows it works and run it.
- For a refactor, run the same checks before and after; behaviour must not move.
- For work in several steps, pair each step with the check that closes it, and
  keep going until every check passes or you hit a blocker you can name.
- Report the command you ran and its result. A check you did not run is
  reported as not run, never as passed.

## Signs you are drifting

- The diff touches files the task never mentioned.
- You are adding a parameter, flag or abstraction "for later".
- The change is several times longer than the problem it solves.
- You are about to say "should work" without having run anything.

When you see one of these, stop, cut back to the request, and re-check.
