# Upstream: diagnosing-bugs

| Field | Value |
|---|---|
| Upstream repository | https://github.com/mattpocock/skills — skill path `skills/engineering/diagnosing-bugs/` (verified at tag `v1.3.1`, 2026-10-08) |
| Pinned commit | `24fe0ef7737efae15c87225755e9f6f5965e4888` (tag `v1.3.1`, hand-ported 2026-10-08) |
| Upstream version | `v1.3.1 (hand-ported 2026-10-08)` |
| Vendored on | 2026-09-13 (imported into the agents repository); moved here 2026-10-01 from its `skills/external-skills/diagnosing-bugs/` |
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
  project's `GLOSSARY.md` for the relevant modules and check ADRs), with a local
  fallback that reads a legacy `CONTEXT.md` and proposes renaming it.
- Phase 6 hand-off removal: nothing to port. Upstream `SKILL.md` at `3cca18b`
  already ends at "Phase 6: Cleanup" with no hand-off, and this copy never carried
  one.
- `scripts/hitl-loop.template.sh` and `agents/openai.yaml` are unchanged upstream
  between `3cca18b` and `v1.3.1`; kept as they are.

## Refreshing

Diff upstream's folder for this skill at a newer tag against this folder. Port
compatible improvements without overwriting the local routing, approval and
evidence contracts listed above, and keep `LICENSE` current. The pin and this
folder's path are kept in `../../../tools/upstream-sources.yaml` (entry `mattpocock-skills`).
`python3 ../../../tools/upstream_skill_check.py report mattpocock-skills` fetches the newer
tag into a temporary folder, compares it and scans it; it calls the network and
installs nothing. Update the pin there, then run
`python3 -m pytest ../../tests/test_declared_skills.py ../../tests/test_app_package.py`.
