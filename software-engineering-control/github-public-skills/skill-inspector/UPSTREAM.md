# Upstream: skill-inspector

| Field | Value |
|---|---|
| Upstream repository | https://github.com/NVIDIA/SkillSpector (path `skills/skill-inspector/`, which holds only `SKILL.md`) |
| Pinned commit | `64c6299931148ef4a07042da023a893f5075f49c` (2026-08-12, "Add Skill Inspector companion skill (#253)"), the only commit that has touched the file |
| Upstream version | `unverified` (the skill folder is not versioned separately from the scanner) |
| Vendored on | 2026-09-30 (moved from the agents repository's `skills/skill-inspector/`) |
| Licence (SPDX) | `Apache-2.0` |
| Upstream copyright | Copyright 2026 NVIDIA CORPORATION & AFFILIATES (from the upstream `LICENSE`) |

`LICENSE` is the upstream repository's root `LICENSE`. Its words match upstream
exactly (compared with whitespace collapsed). Byte identity is unverified,
because the fetch tool collapses whitespace. Upstream ships no `NOTICE` file.

## Local changes

- Appended a `## Local environment (this machine)` section after the upstream
  text: the local SkillSpector CLI path (`~/.local/bin/skillspector`, 2.11.2), the
  static-scan command, the note that LLM analyzers are skipped without a
  provider key, per-skill scanning advice, a batch helper at
  `/tmp/scan3/skillscan.py`, and a 2026-09-13 scan baseline. (As first vendored;
  the paths were made portable on 2026-10-08, below.)
- Added one line before that section (`> Local addition: ...`), which Apache-2.0
  section 4(b) requires for a modified file.
- 2026-10-01 (agents-estate round 10): the local section's scan baseline names
  "the agents repo's `skills/`" instead of a Desktop path (portability).
- 2026-10-08 (skill-maintenance round 2), local section only:
  - the CLI resolves as `skillspector` on `PATH`, or from `SKILLSPECTOR_BIN`
    (was the fixed `~/.local/bin/skillspector` plus a `PATH` export); names
    `uv tool dir --bin` as where `uv tool install` puts it;
  - reports go to the path the user names, else the OS temp directory
    (`$TMPDIR`/`/tmp`, `%TEMP%`) (was a fixed `/tmp/skill-inspector-report.md`);
  - the scan command shows the POSIX form and names the PowerShell
    equivalents;
  - deleted the one-off batch-helper line (`/tmp/scan3/skillscan.py`).
  One edit to upstream text, also 2026-10-08: step 2's `--output` is
  `"${TMPDIR:-/tmp}/skill-inspector-report.json"` instead of the fixed
  `/tmp/skill-inspector-report.json`, and the `> Local addition` line now names
  that change too (Apache-2.0 section 4(b)). Pin re-checked 2026-10-08: it
  is still the only commit on `skills/skill-inspector/` on `main`, and
  upstream's `main` `LICENSE` is word-identical to this `LICENSE`.

Everything else matches upstream at the pinned commit, word for word.

## Refreshing

Fetch `skills/skill-inspector/SKILL.md` at a newer upstream commit, diff it
against this `SKILL.md` above the `Local addition` line, and port the upstream
changes. Keep the local section. The pin and this
folder's path are kept in `../../../tools/upstream-sources.yaml` (entry `nvidia-skillspector`).
`python3 ../../../tools/upstream_skill_check.py report nvidia-skillspector` fetches the newer
version into a temporary folder, compares it and scans it; it calls the network and
installs nothing. Update the pin there, then run
`python3 -m pytest ../../tests/test_declared_skills.py ../../tests/test_app_package.py`.
