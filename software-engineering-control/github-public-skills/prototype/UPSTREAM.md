# Upstream: prototype

| Field | Value |
|---|---|
| Upstream repository | https://github.com/mattpocock/skills — skill path `skills/engineering/prototype/` (present at the pin, checked 2026-10-08) |
| Pinned commit | `24fe0ef7737efae15c87225755e9f6f5965e4888` (tag `v1.3.1`, hand-ported 2026-10-08). Previous base: `3cca18b368ae95cdbdebbff572ccafa662551015`, the merge of PR #1025, which the agents registry mislabelled as tag `v1.2.3` (the real `v1.2.3` tag peels to `6acc160e4e0cd062dbbbd7a1b26ae92855edf07e`) |
| Upstream version | `v1.3.1 (hand-ported 2026-10-08)` (plugin version 1.3.1) |
| Vendored on | 2026-09-13 (imported into the agents repository); moved here 2026-10-01 from its `skills/external-skills/prototype/` |
| Licence (SPDX) | `MIT` |
| Upstream copyright | Copyright (c) 2026 Matt Pocock |

`LICENSE` is upstream's root `LICENSE` (word-identical to the file at the pinned
commit, checked 2026-10-01). Upstream ships one licence for the whole repository, so
it is copied into this folder for the notice to travel with a single-skill install.

## Local changes

- Locally maintained derivative since 2026-09-24: the agents repository rewrote
  routing, dependencies, safety, evidence and approval contracts and kept some
  upstream reference templates. The per-file delta against upstream is **not
  recorded**; the detailed import record is the agents repository's git history
  at `c9e726aeb86e709033b5483028b2f64c85cc30c5`.
- Added `LICENSE` and this `UPSTREAM.md` (2026-10-01).

Changed on 2026-10-01 when the skill moved here:

- `LOGIC.md` step 5 and `UI.md` step 6: replaced the capture step that moved prototypes onto a throwaway branch "the way the SKILL describes" (`SKILL.md` describes no such step and forbids an unauthorized throwaway branch) with capture per `SKILL.md` and promotion only through `implement`'s delivery contract.

Hand-ported to `v1.3.1` on 2026-10-08:

- Compared upstream `SKILL.md` at the previous base `3cca18b` and at
  `v1.3.1`: word-identical. The upstream history of
  `skills/engineering/prototype/` at `v1.3.1` ends at the 2026-08-19
  em-dash sweep, which `3cca18b` already contains, so every file in the
  folder (`LOGIC.md`, `UI.md`, `agents/openai.yaml` included) is unchanged.
  No upstream text to port; no change made.
- Not ported: upstream rule 6's commit-to-a-throwaway-branch capture (it
  stays replaced by the local capture and promotion contract above).
- `CONTEXT.md` to `GLOSSARY.md`: this skill names neither, so nothing to rename.

## Refreshing

Diff upstream's folder for this skill at a newer tag against this folder. Port
compatible improvements without overwriting the local routing, approval and
evidence contracts listed above, and keep `LICENSE` current. The pin and this
folder's path are kept in `../../../tools/upstream-sources.yaml` (entry `mattpocock-skills`).
`python3 ../../../tools/upstream_skill_check.py report mattpocock-skills` fetches the newer
tag into a temporary folder, compares it and scans it; it calls the network and
installs nothing. Update the pin there, then run
`python3 -m pytest ../../tests/test_declared_skills.py ../../tests/test_app_package.py`.
