# Writing project docs

For a README, a CHANGELOG entry, a decision record (ADR) or a how-to that a person
reads. A skill, AGENTS.md or steering file is read by an agent: use
`writing-for-agents` for those.

## Before you write

- Name the reader and the one job they came to do: set it up, change it, decide
  something, or recover it. Write for that job only.
- Read what already exists and edit it. A second page on the same topic drifts
  from the first.
- Every command, flag, path, setting and version you write is one you ran or read
  in this repository. Mark anything else `unverified`.

## README

Answer these, in this order: what it is, in one sentence; how to set it up; how
to run the tests; how to run or use it; where things live; how to release or
deploy it, if anyone does. Commands are exact, copy-paste ready, and say which
folder they run from.

Prove it: follow the README in a fresh clone and fix every step that fails.

## CHANGELOG

- One entry per release, newest first, headed by the version and the date.
- Write what changed for whoever uses the thing, grouped as added, changed,
  fixed, removed and security. Put breaking changes first, with what to do.
- The version in the manifest, the README and the head entry agree, and they
  change in one commit.

## Decision records

One short file per decision that is hard to reverse, or that someone will
question later: `docs/adr/NNNN-short-title.md` (or the folder the repository
already uses), numbered in order and never renumbered.

- **Status:** proposed, accepted, or superseded by NNNN.
- **Context:** the forces and constraints, as facts.
- **Decision:** what was chosen, in one or two sentences, active voice.
- **Consequences:** what gets easier, what gets harder, what is now required.
- **Options considered:** each one, with the reason it lost.

When a decision changes, write a new record that supersedes the old one, and edit
only the old one's status line. Read the records that cover the code before you
change it: the `tdd` and `diagnosing-bugs` skills expect them.

## Finish line

- Every link and path resolves, every command ran (or is marked not run), and the
  version numbers agree.
- Someone who did not write it follows it once. Their first question is the
  missing sentence.
