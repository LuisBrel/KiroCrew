---
name: wizard
description: "Write a step-by-step Markdown checklist for a job only a person can do: setting up a cloud service or a CI secret, clicking through a vendor's dashboard, or a one-off migration or cut-over, on Windows, macOS or Linux. It never reads or sets a secret value. Not for steps the agent can do itself."
---

# Wizard

The output is a checklist that a person follows, stage by stage, for a manual job
that is slow to do and slow to explain each time. It is only a document: nothing
in it runs, opens a browser or collects a value. Start from
`references/checklist-template.md` and keep its order and headings, so that every
checklist reads the same way.

Keep it for one run in a scratch path and remove it afterwards. It goes into the
repository only if the user asks to keep that setup path there.

## Secrets

- When a stage produces a secret, do not read, show, store, log or set it. The
  person copies it from the provider's screen straight into its destination: a
  password manager, CI secret settings, the host's settings page or a local
  secret store.
- Do not create a `.env` file, or any file holding values. Name the keys and where each
  one goes; put no value in the checklist, not even a realistic-looking example.
- Do not put a value on a command line or in an environment variable. When a CLI is
  the right tool, use a form that prompts the person for it; otherwise point to
  the web page.
- Do not ask for a secret in chat. If someone pastes one, do not repeat it, and
  tell them to rotate it.

## Any operating system

Prefer web pages and tools that behave the same everywhere. When a step changes from
one system to another (how to reach a terminal, how a path is written, which
command to type), write the Windows, macOS and Linux form side by side. Do not assume bash, WSL, `open` or
`xdg-open`; write links as plain URLs.

## Steps

1. **List the stages.** Read the repository before asking the user: `.env.example`,
   the README, compose files, framework and CI config. Every secret or variable
   named there must come out of some stage. Look at key names alone. Leave `.env`,
   and anything else that might contain real values, unopened, and ask the user
   which keys it holds. For a
   migration, read the current state, the target, and the steps between them that
   cannot be undone. Show the user the stages in order with the keys each one
   makes, and let them change the list.
   Finish line: every stage is named, and for every value you know where it comes
   from, where it goes and with which tool, and whether it is secret.
2. **Trace each stage.** Write the exact path: the URL, what to click, where the
   value appears, and which key it fills ("Settings → API keys → Create → copy").
   Where you do not know the current screen or command, say so, then check the
   provider's docs or ask; never make a step up.
   Finish line: a stranger could follow every stage on any of the three systems.
3. **Write it.** Copy the template, add one stage per step in the order they depend
   on each other, and number each one `<n>/<N>` with the total at the top. Give
   each stage one task, a "Finished when" box at its end, and a stop gate before anything
   that cannot be undone, saying what to check first. End with the "All keys"
   table.
4. **Check it and hand it over.** Each value found in step 1 is produced by
   some stage and lands somewhere; every CI secret name matches the CI config exactly; the stage count
   is right. The checklist holds no value, no secret-looking string, no command that
   carries a value, no machine-specific path, and a version for each system where
   they differ. Leave the doing to the person: say where the file is, and that it
   is worked top to bottom. To keep it, commit it and add a link from the
   repository's README.
