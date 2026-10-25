---
name: writing-for-agents
description: "Write or trim a document an agent reads: a skill, an AGENTS.md or CLAUDE.md, a steering or rule file, or a doc behind a pointer. Use when creating, editing or pruning one."
---

# Writing for agents

An agent takes the same path through a document every run only when the
document makes that path obvious. These rules are about the path, not about
prose style.

## Pointers

A pointer is a line the agent always sees that says when to open other material:
a skill's description, a line in an index, a "read X before Y" sentence.

- Put the trigger first: the word the task or the user will actually contain.
- Give one trigger per distinct case. Several words for the same case are noise.
- When a must-read file keeps being skipped, sharpen its pointer before you copy
  the file's content into always-on text.
- Every word of an always-on pointer is paid for in every session. Cut anything
  the target file already says.
- Before adding a rule to an always-loaded file, or pruning a lesson bank, read
  `references/rule-banks.md`.

## What goes where

- **Steps** are what the agent does, in order. Keep them in the main file.
- **Reference** is what it looks up: rules, facts, tables. Keep it in the main
  file when every case needs it; move it to its own file behind a pointer when only
  some cases do.
- Keep a topic's rule, its reason and its exceptions together under one heading.
- When the main file is too long to hold in mind, split it by case or by stage
  and point to each part.

## Every step needs a finish line

End each step with a check the agent can see: "every caller updated and the suite
passes", not "understand the code". A vague finish line makes the agent stop
early. When later steps tempt it to rush the current one, sharpen the current
step's check first; hide the later steps behind a hand-off only when that fails.

## Rules

- Write a rule as a trigger and a prohibition, "When X, do not Y", and add what to
  do instead when that is not obvious. On large measured rule sets, triggered
  prohibitions helped, while plain advice ("follow the existing style") often hurt.
- Always give the trigger. A rule with no "when" fires where it should not.
- Delete a rule the agent already follows without it. If removing a line changes
  nothing, it was costing context for nothing.
- Name a whole behaviour with one word the model already knows ("tracer bullet",
  "red test") instead of a sentence that spells it out.

## Pruning

- Say each thing in one place. A copy drifts, and a repeated rule looks more
  important than it is.
- Do not restate what the agent can look up in one step (`--help`, a config file,
  the folder layout). Write down only what it cannot find: the unwritten rule, the
  reason behind a choice, the trap.
- Remove lines that no longer match the code or the task. A stale rule is worse
  than a missing one: it is specific, confident and wrong.

## When the document is a skill

- Name it after what is inside, in a few words.
- A skill the agent should find by itself needs a description that lists its
  triggers. That description sits in context all the time, so keep it short.
- A skill that only a person starts by name can set
  `disable-model-invocation: true`. It then costs nothing until it is called, but
  no other skill can reach it.
- Split off a new skill only when it has its own trigger, or another skill must
  be able to reach it.
