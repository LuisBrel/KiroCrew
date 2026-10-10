---
name: wizard
description: "Generate a step-by-step Markdown checklist that walks a human through steps only they can perform, on Windows, macOS or Linux. Use when provisioning infrastructure, setting up credentials or CI secrets, walking an unfamiliar third-party dashboard, or running a one-off migration or cutover. Never reads, writes or sets secret values. Don't invoke this for steps the agent can perform itself."
---

# Wizard

A **wizard** is a Markdown checklist that walks a human, stage by stage, through a
manual procedure that is tedious to do by hand and tedious to re-explain every
time. Each stage names the URL to open, says exactly what to click and copy, names
the destination for each value and the tool the human uses to put it there, puts a
stop gate before any irreversible action, and shows progress (`Stage 2/5`). It
might configure third-party services, run a one-off migration, or move the project
from one state to another.

A wizard is a document, not a script: nothing runs, nothing opens a browser, and
nothing captures values. Start from
[references/checklist-template.md](references/checklist-template.md); keep its
section order and wording so every wizard reads the same.

A wizard is ephemeral by default: written for one run to a scratch path, deleted
when the job is done. Commit it only when the user wants a repeatable setup path
that should live in the repository.

## Secret boundary

- The skill and anything it generates never read, echo, store, log or set a secret
  value. A secret travels only from the provider's screen into the human's own
  destination tool (password manager, the CI provider's secret settings, the
  hosting platform's settings, a local secret store), typed or pasted by the human.
- Never write `.env` or any other file with values. The checklist names keys and
  their destinations only; it contains no values, secret or public, and no example
  that looks like a real key.
- Never put a value in a command line, an environment variable assignment or a
  file. When a destination's own CLI is the right tool, name only a form that
  prompts the human for the value; otherwise point at the destination's web UI.
- Do not ask the user to paste a secret into the conversation. If one is pasted,
  do not repeat it, and tell the user to rotate it.

## Platform neutrality

Prefer web UIs and tools that behave the same on Windows, macOS and Linux. Where a
step differs by operating system (opening a terminal, a path, a command), give all
three variants in the stage. Do not assume bash, WSL, `open`, `xdg-open` or a
particular shell; write URLs as plain links for the human to open.

## Process

### 1. Scope the procedure

Work out every manual step the human must take and every value produced along the
way. Read the repository first; do not ask cold:

- For setup: `.env.example`, `README`, `docker-compose*`, framework configuration
  and CI configuration (every secret or variable reference there is a value the
  checklist must produce). Read key names only. Do not open `.env` or any other
  file that may hold real values; if one exists, ask the user which keys it defines.
- For a migration or transition: the current state, the target state, and the
  irreversible actions between them.

Then show the user the ordered list of stages and the keys each produces, and
confirm: they may add, drop or reorder.

**Done when:** every stage is named in order, and for each value you know (a)
where the human gets it, (b) its destination and the tool the human uses to put it
there (or nowhere; some stages are pure actions), and (c) whether it is secret or
public.

### 2. Map each stage's journey

For each stage, write the precise path a human follows: which URL to open, what to
do there, where a value is shown, which key it fills, for example "Dashboard →
Developers → API keys → Reveal test key → copy". Where you do not actually know the
current UI or the exact command, say so and ask the user or check the provider's
documentation: never invent steps that may not exist.

**Done when:** every stage traces to concrete instructions a stranger could follow
on any of the three operating systems.

### 3. Author the checklist

Copy `references/checklist-template.md` to the target path. Replace the example
stage with one stage per step, in dependency order, and set every `Stage n/N` and
the stage count in the header. Keep each stage to one focused task. Every stage
ends with an observable "Done when" box; every irreversible action gets a stop gate
that says what to check before continuing. Close with the summary table: every key,
whether it is secret, its destination, and a box to tick.

### 4. Verify and hand off

- Trace it statically: every value from step 1 has a stage that produces it and a
  destination; every CI secret or variable name in the checklist exactly matches a
  reference in the CI configuration; the stage count matches the stages written.
- Scan the checklist: no values, no secret-looking literals, no command line that
  carries a value, no absolute machine paths, and every operating-system-specific
  step has all three variants.
- Do not perform the steps yourself. Tell the user where the checklist is and that
  they work through it in order, ticking each box. If it is a repeatable setup path
  and the user wants it kept, commit it and link it from the README.
