# Change log

This is the Software Engineering Control app's change log, built from the
consolidation round reports. How the 0.1.0 package's skill list grew (6, then 19,
then 22 skills) is described in r3-software-engineering.md, r5-engineering-skills.md
and r11-agents-cleanup.md, not here.

## Unreleased: round 3 (2026-10-08)

- `tdd` in this app is canonical for the app. The host's personal copy at `~/.kiro/skills/tdd` is independent and is left untouched; the two are not reconciled (decided 2026-10-08).

## 0.3.0: skills absorbed, re-pinned and ported to upstream v1.3.1

- Round 2 of the 2026-10-08 apps audit. (source: kirocrew-apps-audit/round2/software-engineering-control.md)
- Six mattpocock skills are now maintained here under `skills/`: `grilling`, `handoff`, `implement`, `wait-what`, `wizard` and `resolving-merge-conflicts` (deleted upstream in `v1.3.0`). Each keeps upstream's MIT copyright and licence text in `NOTICE.md`; their `github-public-skills/` copies are removed.
- `wizard` is platform-neutral and never writes a secret: its bash `template.sh` (which ran `gh secret set` and wrote `.env`) is replaced by a Markdown checklist the human follows.
- `karpathy-guidelines` is replaced by `coding-discipline`, a clean-room rewrite: upstream publishes no LICENSE file, so its text could not be kept. All eight agents that loaded it, and three more, now load `coding-discipline`.
- The seven remaining mattpocock skills are hand-ported to `v1.3.1` (`24fe0ef`). The old pin `3cca18b` is recorded as what it is, the merge of PR #1025, not tag `v1.2.3` (`6acc160e`). The glossary file is `GLOSSARY.md`; a legacy `CONTEXT.md` is still read.
- `skill-inspector` no longer hardcodes `~/.local/bin` or `/tmp` paths; `codebase-design`'s HTML report loads no CDN script by default.
- Routing: `data/roster.v1.json` gains `specialistDomains` (one specialist per in-team domain) and `tools/route_work.py` reports it as `local_specialists`. The conductor's roster names each specialist's skills, its own team rule routes neighbour work instead of handing it back to itself, and the conductor skill's Team lines match the roster (including `session-folders`).
- Agents gain obvious missing skills: `code-reviewer-swe` adds `tdd` and `security-review`; `ui-engineer-swe` and `database-specialist-swe` add `diagnosing-bugs`; `database-specialist-swe`, `documentation-engineer-swe` and `repo-maintainer-swe` add `coding-discipline`.

## 0.2.1: every neighbour lane routes to that app's own conductor

- Round 24; the report is dated 2026-10-05. (source: integration-r10.md R22-F5a-2, r24 A23)
- `library/agent-system/registries/neighbour-teams.yaml` routes venture-control, aws-operations, research-studio and agentic-voice-crew-bridge to each app's own conductor (`venture-control-conductor`, `aws-operations-conductor`, `research-studio-conductor`, `agentic-voice-crew-bridge-conductor`), each `declared` in its app.json. They routed to `engineering-platform-lead`, `aws-agent` and `rs-supervisor` (all `chosen`), and voice was `no-target`. (source: integration-r10.md R22-F5a-2)
- `voice-runtime-operations` now routes (exit 0) instead of escalating (exit 3). Tests pin all six neighbour conductors exactly and still cover exit 3 and exit 5 with a built registry. ROUTING.md and README.md match. (source: r24 A23)

## 0.2.0: one tree, a conductor and eleven skill-backed specialists

- Rounds 13 and 14; the reports date both 2026-10-02. (source: integration-r10.md)
- The separate `software-engineering/` source tree is folded into this app, which is now the only copy. `tools/import_software_engineering.py` is retired. (source: r13-se-unified.md)
- The 29 persona wrappers are replaced by a conductor, `software-engineering-lead-swe`, and eleven skill-backed specialists, each with minimal local tools and its skills as `skill://` resources. Only reads are auto-approved; every file write and shell command asks. (source: r13-se-unified.md)
- Upgrading from 0.1.0 drops the 27 retired persona agents; `software-architect-swe` keeps its name with a new definition. (source: README.md)
- `app.json` goes from 0.1.0 to 0.2.0: 12 agents, 23 skills (adds `setup/session-folders`), and `mcpTools` declares only the two folder tools. (source: r13-se-unified.md)
- `setup/session-folders.json` declares the 13-folder Software Engineering tree. The conductor creates only the missing folders with `chat_folder_create`, one approved call at a time. The vendored checker accepts `software-engineering-lead-swe` as this app's conductor, and the planner can read the folder tree from stdin (`--existing -`). (source: r13-se-unified.md, r13-session-folders.md, r14-apple-se.md, r14-polish.md)
- 30 bugs fixed in `route_work.py`, `validate_kit.py`, the drift check, the source index, the dashboard helper (proxies ignored, `..` paths refused) and the skills' hygiene and report validators. (source: r13-se-unified.md)
- `dashboard_api.py` and its test moved out of the app to the repository's own `tools/` and `tests/`. (source: r13-session-folders.md)
- The skills' validators were hardened: SQL row-cap, `EXPLAIN ANALYSE` and `TABLE` bypasses are blocked, four-part versions are accepted, a drive-relative path is rejected, and bad input exits 2 instead of crashing. Three validators moved from CRLF to LF. (source: r14-apple-se.md)
- The 15 `github-public-skills/*/UPSTREAM.md` "Refreshing" paragraphs point at `tools/upstream_skill_check.py` instead of the retired importer. (source: r14-apple-se.md)
- Apple and learning work routes to those apps' own conductors. (source: r14-apple-se.md)

## 0.1.0: generated persona package

- Generated by `tools/import_software_engineering.py` from the separate `software-engineering/` source tree. (source: r3-software-engineering.md, r13-se-unified.md)
- 29 persona agents with no tools and no installed skill, and 22 skills. (source: r13-se-unified.md)
