# Third-party skills: the `github-public-skills/` convention

## Rule

A skill written by someone else lives at
`<app>/github-public-skills/<skill>/`, never under `<app>/skills/`. The app
manifest names it by that path:

```json
"skills": [
  "skills/my-own-skill",
  "github-public-skills/<skill>"
]
```

`skills/` holds only skills authored for this repository. The folder name tells a
reader, at a glance, which skills carry someone else's licence and need an
upstream refresh. One exception: a third-party skill that an app has taken over
for good, maintained locally and no longer refreshed from upstream, may move to
`skills/<skill>/` with a `NOTICE.md` that names the upstream and carries its
licence text verbatim. Software Engineering Control did this for six mattpocock
skills on 2026-10-08.

Every `github-public-skills/<skill>/` folder contains:

- the upstream licence file(s), unchanged (`LICENSE`, plus `LICENSE-MIT`,
  `NOTICE` or similar when upstream ships them);
- `UPSTREAM.md`, in the template below;
- the skill itself (`SKILL.md` and its sidecars).

Only permissive licences are admitted (MIT, Apache-2.0, BSD-2-Clause,
BSD-3-Clause). Anything else, or a licence you cannot name, stops the import
until the owner decides.

## Vendor-managed and proprietary skills: `vendor-skills/`

A skill whose licence is not permissive but which the owner has decided to keep
(vendor-managed or proprietary, such as the Ego Lite `ego-browser` adapter, whose
upstream repository says MIT but whose installer delivers and upgrades it) lives at `<app>/vendor-skills/<skill>/`, never under
`github-public-skills/` or `skills/`, and the manifest names it by that path. It
carries an `UPSTREAM.md` in the template below, with `unverified` wherever the
vendor publishes nothing, and the vendor's licence file when one ships. Keep the
vendor's own `SKILL.md` verbatim under `references/vendor-SKILL.md` and make the
top-level `SKILL.md` a local router, so an upgrade is imported and diffed by a
tool instead of overwriting local rules; no vendor installer or upgrade may
write the app's copy or be linked to it. Adding one needs the owner's licence
decision first.

## Why the path works

KiroCrew registers an app skill from `app_root / <manifest path>`. It requires
only that the path stays inside the app and is a directory. The registered name
is the folder's basename, so `github-public-skills/tdd` still registers as
`tdd` (`kiro_crew/apps/bridges.py`, `_register_skills`). An app's own
verifier must accept the same thing; check it before moving a skill.

## `UPSTREAM.md` template

```markdown
# Upstream: <skill>

| Field | Value |
|---|---|
| Upstream repository | https://github.com/<owner>/<repo> — or `unverified` |
| Pinned commit | <full SHA> — or `unverified` |
| Upstream version | <tag or package version> — or `unverified` |
| Vendored on | YYYY-MM-DD |
| Licence (SPDX) | <SPDX expression, e.g. `MIT`, `Apache-2.0 AND MIT`> — or `unverified` |
| Upstream copyright | <holder, as the licence or NOTICE states it> |

## Local changes

- <each change made to the upstream files, one line each, or "none">

## Refreshing

<how to diff a newer upstream against this folder, and which check to re-run>
```

When a field cannot be checked, write `unverified`. Never invent a URL, a
commit or a licence.

## Adding a new third-party skill

1. Confirm the licence is on the permissive list above.
2. Copy the upstream skill folder to `<app>/github-public-skills/<skill>/`.
   Keep the upstream licence file(s) next to it.
3. Write `UPSTREAM.md` from the template. Record every local edit.
4. Add `"github-public-skills/<skill>"` to the app manifest's `skills` list.
5. Run the app's own verifier and tests.
6. Add an entry to `tools/upstream-sources.yaml` (repository root) and check that
   `python3 tools/upstream_skill_check.py list` shows it.

## Current inventory (2026-10-08)

| App | Third-party skills |
|---|---|
| venture-control | none (`github-public-skills/graphify` was dropped on 2026-10-08: it needed a command runner and a PyPI install at run time) |
| software-engineering-control | none (the former mattpocock and SkillSpector copies were retired on 2026-10-21; their methods live in app-owned skills written in the app's own words, with `PROVENANCE.md` where appropriate) |
| learning-hub | none (`github-public-skills/book-to-skill` was dropped on 2026-10-08) |
| aws-operations, research-studio, pipeline-studio, agentic-voice-crew-bridge | none |
| apple-engineering-control | none (the Apple Protocol library is the owner's own Apache-2.0 kit) |
| personal-crew | `github-public-skills/i-have-adhd` (ayghri/i-have-adhd, `MIT`); vendor-managed: `vendor-skills/ego-browser` (Ego Lite, `MIT` per citrolabs/ego-lite; installer-delivered) |

## History moved from the agents repository (2026-10-01)

Until round 11 the agents repository kept a skill catalog, an origin register
(`skills/EXTERNAL-OWNERS.md`) and a licence page (`skills/ATTRIBUTION.md`). Every
package they described now lives in an app here, and the pins, licences and
copyright lines they recorded are in each folder's `UPSTREAM.md` and in
`tools/upstream-sources.yaml`. What they held beyond that:

- `karpathy-guidelines` and `skill-inspector` were catalogued `local` in agents
  but are third-party; both moved to software-engineering on 2026-09-30, which was
  folded into software-engineering-control on 2026-10-02. On 2026-10-08
  `karpathy-guidelines` was replaced by `coding-discipline`, a clean-room rewrite,
  because upstream publishes no LICENSE file.
- Software Engineering Control retired `coding-discipline` and its last
  `github-public-skills/` folders on 2026-10-21. Its `brel-skill`,
  `coding-lessons`, `code-review`, `codebase-design`, `diagnosing-bugs`, `tdd`
  and `writing-for-agents` are now maintained in the app's own words.
- The 13 mattpocock skills and `book-to-skill` moved out on 2026-10-01. The
  detailed mattpocock import, exclusion and scanner record is in the agents
  repository's Git history at `c9e726aeb86e709033b5483028b2f64c85cc30c5`. On
  2026-10-08 six of them (deleted upstream in `v1.3.0`) were absorbed into
  software-engineering-control `skills/`, the other seven were hand-ported to
  `v1.3.1`, and `book-to-skill` was dropped from learning-hub.
- `linkedin` moved to personal-crew `skills/` on 2026-09-30. On 2026-10-01
  (round 9) it was merged into that app's `ego-browser` skill
  (`vendor-skills/ego-browser`), so the app has no `linkedin` skill any more.
- `last30days` is third-party software outside every app
  (`~/.codex/skills/last30days`), tracked only as a `local_abs_paths` entry in
  `tools/upstream-sources.yaml`. It went from `v3.24.0` to `v3.25.0` on
  2026-09-27, after the vendored copy was verified pristine against the old pin
  and a static SkillSpector scan reported no HIGH or CRITICAL finding. A
  tracking entry is not an installation.
- The `security-review` name overlap was closed on 2026-09-28: the venture and
  Apple variants are `venture-security-review` and `apple-security-review`, and
  the bare name belongs to software-engineering-control.
- Upstream state last measured 2026-09-27 (book-to-skill 2026-09-28):
  mattpocock `v1.2.3` current; book-to-skill a post-`v1.4.0` snapshot;
  i-have-adhd pinned by commit, as upstream has no tags. The mattpocock pin
  `3cca18b` turned out to be the merge of PR #1025, not tag `v1.2.3`; since
  2026-10-08 the seven kept skills pin `v1.3.1` (`24fe0ef`) in their `UPSTREAM.md`
  and in `tools/upstream-sources.yaml`, whose `report_subpaths` maps each copy to
  its upstream folder.
- The earlier ownership notes and dated measurements are agents blob
  `b62a7461cd30bf72683c776f77debd2de8e992ab` (`git show <sha>` in agents).

## Refreshing a third-party skill

A refresh is never automatic. Review upstream's changes against the pin and the
local adaptations, port what is compatible without overwriting local routing,
approval, state or review contracts, keep the licence, update `UPSTREAM.md`, and
rerun the skill's fixtures and a security review. Never run an automatic
latest-version installer or copy upstream over the folder.
