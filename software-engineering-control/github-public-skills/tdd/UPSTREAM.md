# Upstream: tdd

| Field | Value |
|---|---|
| Upstream repository | https://github.com/mattpocock/skills — skill path `skills/engineering/tdd/` (verified at tag `v1.3.1`, 2026-10-08) |
| Pinned commit | `24fe0ef7737efae15c87225755e9f6f5965e4888` (tag `v1.3.1`, hand-ported 2026-10-08) |
| Upstream version | `v1.3.1 (hand-ported 2026-10-08)` |
| Vendored on | 2026-09-13 (imported into the agents repository); moved here 2026-10-01 from its `skills/external-skills/tdd/` |
| Licence (SPDX) | `MIT` |
| Upstream copyright | Copyright (c) 2026 Matt Pocock |

Previous base: `3cca18b368ae95cdbdebbff572ccafa662551015`, the merge commit of
upstream PR #1025, which the agents registry mislabelled as tag `v1.2.3` (the real
`v1.2.3` peels to `6acc160e4e0cd062dbbbd7a1b26ae92855edf07e`). The 2026-10-08 port
compared `3cca18b` with `v1.3.1`.

`LICENSE` is upstream's root `LICENSE` (word-identical to the file at `v1.3.1`,
checked 2026-10-08). Upstream ships one licence for the whole repository, so
it is copied into this folder for the notice to travel with a single-skill install.

## Local changes

- Locally maintained derivative since 2026-09-24: the agents repository rewrote
  routing, dependencies, safety, evidence and approval contracts and kept some
  upstream reference templates. The per-file delta against upstream is **not
  recorded**; the detailed import record is the agents repository's git history
  at `c9e726aeb86e709033b5483028b2f64c85cc30c5`.
- Added `LICENSE` and this `UPSTREAM.md` (2026-10-01).

Changed on 2026-10-08 (hand-port of `3cca18b` → `v1.3.1`):

- `SKILL.md`: ported upstream's `CONTEXT.md` → `GLOSSARY.md` rename (read the
  project's `GLOSSARY.md` for domain vocabulary and respect ADRs), with a local
  fallback that reads a legacy `CONTEXT.md` and proposes renaming it.
- `SKILL.md`: added a local `## Mutation-proof checks` section (local wording, not
  upstream text): a new or changed test must first fail against the old behaviour
  and against a mutated input; a changed expectation becomes an exact new
  assertion, never a widened one; plus selected-test-ran, mutation-applied and
  baseline-first checks. Adapted from the owner's live `tdd` copy, which was not
  changed.
- Not ported: upstream's "call the Skill tool with codebase-design" wording
  (Claude-specific). `tests.md`, `mocking.md` and `agents/openai.yaml` are
  unchanged upstream between `3cca18b` and `v1.3.1`.

**Drift with a live copy (not changed).** Luis's Windows host has a different `tdd` at `~/.kiro/skills/tdd/SKILL.md`: the fuller near-upstream text plus a local `## Mutation-proof checks` section about mutation-harness hygiene, still naming `CONTEXT.md`. This `SKILL.md` is the coordinator stub that depends on `implement`'s delivery contract; since 2026-10-08 it carries its own mutation-proof section. `tests.md` and `mocking.md` were byte-identical on 2026-10-01. Decided 2026-10-08 (Luis): this app's copy is canonical for the app, and the host copy is independent and left untouched, so they are not reconciled.

## Refreshing

Diff upstream's folder for this skill at a newer tag against this folder. Port
compatible improvements without overwriting the local routing, approval and
evidence contracts listed above, and keep `LICENSE` current. The pin and this
folder's path are kept in `../../../tools/upstream-sources.yaml` (entry `mattpocock-skills`).
`python3 ../../../tools/upstream_skill_check.py report mattpocock-skills` fetches the newer
tag into a temporary folder, compares it and scans it; it calls the network and
installs nothing. Update the pin there, then run
`python3 -m pytest ../../tests/test_declared_skills.py ../../tests/test_app_package.py`.
