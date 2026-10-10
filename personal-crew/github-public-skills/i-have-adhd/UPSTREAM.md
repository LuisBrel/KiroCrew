# Upstream: i-have-adhd

| Field | Value |
|---|---|
| Upstream repository | https://github.com/ayghri/i-have-adhd |
| Pinned commit | `839872f9d1cd634fed642b4589ce7226199cc15f` — the pin the agents repository recorded on 2026-09-28. The vendored `SKILL.md` does **not** match it (see Local changes); the revision it was actually copied from is unverified |
| Upstream version | unverified — the repository publishes no tags |
| Vendored on | unverified — upstream recorded 2026-09-28; moved into this app 2026-10-01 |
| Licence (SPDX) | `MIT` |
| Upstream copyright | Copyright (c) 2026 Ayoub Ghriss |
| Upstream paths | `skills/i-have-adhd/SKILL.md`; `LICENSE` at the repository root |

Moved byte for byte on 2026-10-01 from the agents repository's
`skills/external-skills/i-have-adhd/` (`SKILL.md` sha256
`5349696d04e0489924b912e875d18b4b0a926ed69d6e61d45e77d44cb2821107`).

## Local changes

Compared on 2026-10-01 against both files at the pinned commit:

- `LICENSE`: none. Byte-identical (sha256 `8acbb618089b738404f76ac60fca1aaa995d9a87995eddf95f0b777acd7f7d2c`).
- `SKILL.md` front matter: `always: true` added. KiroCrew injects an `always: true`
  skill into every session, so installing this app makes the policy always-on.
- `SKILL.md` front matter: `metadata` restructured from `tags:`/`category:` strings
  into a `hermes:` block (`tags` list, `category`, `related_skills: []`).
- `SKILL.md` rule 9 is worded differently from the pin: "Cap lists at 5 items"
  (split into do now / later) instead of "Cap lists to 5 items" (group and rank,
  retain the rest, never omit relevant items). Whether it is an earlier upstream
  revision or a local edit is unverified.
- This `UPSTREAM.md` is new. No other file was added or changed.

## Not this copy

Luis's live Windows copy at `~/.kiro/skills/i-have-adhd/SKILL.md` is a different
file: 6,813 bytes, sha256
`938d0e350a0c2b0e2e6c3a9032542e062846d108e0f89dd27c798ba5b436397e`, against this
copy's 6,861 bytes. It was compared read-only on 2026-10-01 and not touched.

## Refreshing

1. Fetch `skills/i-have-adhd/SKILL.md` and `LICENSE` at the newer upstream commit.
2. Diff them against this folder, and re-apply only the local changes above that
   are still wanted. `always: true` is the one that changes behaviour.
3. Record the new commit here and in kirocrew_apps
   `tools/upstream-sources.yaml` entry `i-have-adhd`.
4. From the app root, run `python3 -B -m pytest tests -q` and the skill validator on
   `github-public-skills/`.
