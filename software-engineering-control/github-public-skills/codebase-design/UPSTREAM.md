# Upstream: codebase-design

| Field | Value |
|---|---|
| Upstream repository | https://github.com/mattpocock/skills — skill path `skills/engineering/codebase-design/` (verified at tag `v1.3.1`, 2026-10-08); `references/glossary-format.md` and `references/adr-format.md` derive from `skills/engineering/domain-modeling/` (`GLOSSARY-FORMAT.md`, `ADR-FORMAT.md`) |
| Pinned commit | `24fe0ef7737efae15c87225755e9f6f5965e4888` (tag `v1.3.1`, hand-ported 2026-10-08) |
| Upstream version | `v1.3.1 (hand-ported 2026-10-08)` |
| Vendored on | 2026-09-13 (imported into the agents repository); moved here 2026-10-01 from its `skills/external-skills/codebase-design/` |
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

Changed on 2026-10-01 when the skill moved here:

- Added `references/glossary.md` (local wording, not upstream text): the rewritten `SKILL.md` had dropped the module/interface/depth/seam/adapter/leverage/locality vocabulary that `DEEPENING.md`, `DESIGN-IT-TWICE.md` and `references/html-report.md` still pointed at. Those three now point at the glossary, and `SKILL.md` names it.
- `references/html-report.md`: marked optional, saved at a user-named path instead of the OS temp directory, CDN scripts only with the user's consent (else inline styles and SVG), Mermaid `securityLevel` `loose` -> `strict`.
- `references/domain-records.md`: removed the pointer to the retired `domain-modeling` compatibility templates.
- `agents/openai.yaml`: `short_description` now matches the skill's three routes.

Changed on 2026-10-08 (hand-port of `3cca18b` → `v1.3.1`):

- Renamed `references/context-format.md` → `references/glossary-format.md`, matching
  upstream's `domain-modeling/CONTEXT-FORMAT.md` → `GLOSSARY-FORMAT.md`: `CONTEXT.md`
  → `GLOSSARY.md`, `CONTEXT-MAP.md` → `GLOSSARY-MAP.md`, "Context Map" → "Glossary
  Map". Added a local bullet: legacy `CONTEXT-MAP.md` / `CONTEXT.md` files are read
  and a rename is proposed.
- `DESIGN-IT-TWICE.md`: "CONTEXT.md vocabulary" → "the project's GLOSSARY.md
  vocabulary" (upstream change).
- `SKILL.md`: domain route points at `references/glossary-format.md` (GLOSSARY.md);
  procedure step 1 reads `GLOSSARY.md` / `GLOSSARY-MAP.md` with a local fallback
  for a legacy `CONTEXT.md`; the vocabulary line separates the architecture
  glossary from the project's `GLOSSARY.md`; step 4 says a rendered report loads no
  network script by default.
- `references/glossary.md` and `references/domain-records.md`: project domain terms
  now live in `GLOSSARY.md` / `GLOSSARY-MAP.md`.
- `references/html-report.md` (local): the default scaffold is now self-contained,
  with an inline `<style>` block, a Content-Security-Policy that blocks remote
  loads, and an inline-SVG graph as the workhorse pattern. Tailwind and Mermaid
  moved to an "Optional CDN variant (consent required)" section; default output
  carries no `<script>` tag.
- Unchanged upstream between `3cca18b` and `v1.3.1`: `SKILL.md`, `DEEPENING.md`,
  `agents/openai.yaml` and `domain-modeling/ADR-FORMAT.md`. Not ported: upstream's
  `SKILL.md`-as-glossary links in `DEEPENING.md` / `DESIGN-IT-TWICE.md` (this copy
  keeps `references/glossary.md`).

## Refreshing

Diff upstream's folder for this skill at a newer tag against this folder. Port
compatible improvements without overwriting the local routing, approval and
evidence contracts listed above, and keep `LICENSE` current. The pin and this
folder's path are kept in `../../../tools/upstream-sources.yaml` (entry `mattpocock-skills`).
`python3 ../../../tools/upstream_skill_check.py report mattpocock-skills` fetches the newer
tag into a temporary folder, compares it and scans it; it calls the network and
installs nothing. Update the pin there, then run
`python3 -m pytest ../../tests/test_declared_skills.py ../../tests/test_app_package.py`.
