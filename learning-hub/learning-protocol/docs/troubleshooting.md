# Troubleshooting

## Skills do not appear in the host application

1. Confirm the host application is pointed at the directory containing individual skill folders, not the package root.
2. Confirm each folder contains `SKILL.md` with valid `name` and `description` frontmatter.
3. Restart/rescan the skills directory if required by the host.
4. Run `python3 scripts/doctor.py --skills-root <path>`.

## The assistant forgets progress

- Open the same workspace for every session.
- Require the assistant to read state before answering.
- Use `session_cli.py latest` and the progress summary to resynchronize.
- Treat chat memory as a convenience, never the master record.

## The assistant marks topics mastered too early

- Inspect evidence stages with `progress_cli.py topic`.
- Require independent execution, transfer, and delayed retention.
- Remove or correct false state through an audited migration, not by fabricating replacement evidence.

## Responses become huge or passive

- Invoke Learn mode and W08.
- Require one observable target and one learner action per turn.
- Move long reference material into skill `references/` instead of always-loaded Rules.

## A generated course follows chapter order blindly

- The deterministic bootstrap is only a draft.
- Run W04, verify prerequisites, inspect examples/figures/tables, and add outside-source foundations.

## RAG retrieves the wrong authority

- Separate indexes by source type/domain.
- include authority and source IDs in metadata
- query the active official source first
- do not let learner notes outrank official course scope

## An arithmetic, symbolic, or code result looks wrong

- run the Verification Engineer method
- preserve the conflicting outputs
- compare inputs, units, domains, versions, and rounding
- add a regression test after correction

## Review backlog explodes

- prioritize prerequisite/high-risk items
- cap daily review time
- suspend redundant/low-value items rather than skipping all reviews
- reduce new-item intake and recalibrate the roadmap

## `book-to-skill` install fails

- verify `git` and Python are available
- confirm the requested ref exists
- use a clean target or explicit replace after backup
- run the upstream extractor check and review missing optional dependencies
- do not enable automatic installations in an untrusted environment
