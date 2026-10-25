---
name: grilling
description: "Stress-test a plan by putting its open decisions to the person who owns them: a live interview, an interview that also records terms and decisions, or a written questionnaire for someone else."
---

# Grilling

Find the decisions a plan still depends on, and get them made by the person who
owns them.

## Modes

- **Interview:** ask the user, a few questions at a time.
- **Interview and record:** the same, then write down the agreed terms and the
  important decisions (the `codebase-design` skill's terms help when the decisions are about code structure).
- **Questionnaire:** for someone who is not here. Write every question into one
  Markdown file, and do not send it.

## Steps

1. Read the plan and the decisions already made. Look facts up yourself with your
   read tools; do not ask the user for anything you can find.
2. Keep one record per open decision: its ID, the options, what it depends on, the
   known facts, what is still unsure, who owns it, the answer and what follows.
3. Live: ask only what can be answered now, in small rounds. Do not ask again what
   is settled, and do not answer for the user. Your recommendation is a proposal,
   not a decision. Keep to any time or question limit the user set.
4. Questionnaire: state the purpose, who it is for and the context, leave a space
   for each answer, and offer an "unknown, needs research" choice. Group the
   questions by theme and ask each thing once. Keep the recipient's details private.
5. Finish with two lists: decisions made, decisions still open. An open question is
   not agreement.

When the interview is over, do not start building or send anything outside unless
that was asked for separately. An interview creates no issue, branch, commit,
account or message. For a plan that spans many sessions, use the planning modes
of `software-engineering-control`.
