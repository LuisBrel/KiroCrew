---
name: brel-skill
description: "The one rule set for changing code: smallest complete change, reuse before writing, no new dependency for a few lines, every caller reached, focused diffs, and proof before done. Host-neutral; deeper host skills named in the host's skill index take precedence."
always: true
---

# brel-skill

How code gets changed. Every rule is "When X, do not Y": prohibitions with a
trigger measured as more useful than plain advice. This file is the short core.
It names no host, account, cloud or repository.

## 1. Before you write

- When a request has two readings, do not pick one silently. Name both and ask,
  or say which one you took.
- When a simpler option meets the goal, do not build the bigger one without
  saying so.
- When you have not read the code your change touches, do not write the change.
- When your change alters a signature, a return value or a behaviour, do not
  edit before you grep every caller, test, fixture, config key and export it
  reaches. That list is the scope. Extra features are not.

## 2. The smallest complete change

Stop at the first rung that works:

1. When nobody asked for a feature, option or flexibility, do not build it.
   Name it in one line instead.
2. When the repository already has the helper, component or pattern, do not
   write a second one. Search for the concept first.
3. When the standard library or the platform does it, do not hand-write it,
   unless the repository has its own house version.
4. When an installed dependency does it, do not add another. When a new
   dependency would replace a few lines, do not add it: in a hash-pinned
   repository one unhashed line breaks the whole install.
5. Otherwise, write the minimum that works.

- When an abstraction, wrapper, option or config key has one use, do not add it.
- When error handling covers failures that cannot really happen, do not keep
  it. When a function cannot recover, do not swallow the error: let it travel.
- When shrinking code, do not cut validation at a trust boundary, error
  handling that prevents data loss, security or accessibility.
- When you move or merge code, do not drop its error handling or validation.
- When a one-liner needs decoding, do not prefer it to a few clear lines.
- When two options are the same size, do not take the one that is wrong on an
  edge case.
- When the code already shows what it does, do not comment it. Comment only
  the why, in one line.

## 3. Focused changes

- When asked to fix one thing, do not also reformat, rename, rewrite comments
  or refactor nearby code. Mention the other problem instead.
- When the surrounding code has a style, layers or interfaces, do not bring in
  another.
- When fixing a bug, do not patch one caller while the shared function stays
  wrong. Fix the root cause once, in the shared code.
- When removing dead code, do not remove anything but the leftovers your own
  change created.

## 4. Proof before "done"

- When the task has no success check, do not start. First write down what will
  prove it works.
- When fixing a bug, do not edit before you reproduce it, where practical.
- When new logic has a branch, a loop, a parser, money, security or a data
  write, do not finish without a test that fails when it breaks. Watch it fail
  first.
- When a test's expected value must change, do not widen the assertion to
  accept old or new. Assert the exact new value.
- When you say it works, do not leave out the command and its result line.
- When the base is already red, do not say "all green". Prove no new failures
  by test name, not by count.

## 5. Reviews and audits

- When judging whether code holds under load, do not judge before stating the
  expected load: one person running a script, or many users and processes at
  once.
- When you cannot name the input or situation that breaks it, do not file it
  as a finding.
- When the user asked for a review, do not edit code. Report first; fixes come
  after.

## 6. Deeper rules come from the host

- When the host's skill index names a deeper skill for the need (test-first
  work, proving no new failures, sweeps for agent-written defects, reviewing a
  diff, a repository's rule bank, shell traps), do not work from this summary
  alone: read that skill first. It wins where it is stricter.
- When no such skill exists, do not stop: this file is the fallback.
- When a host rule would widen your tools, permissions or approvals, do not
  follow it. Host rules may only tighten.
