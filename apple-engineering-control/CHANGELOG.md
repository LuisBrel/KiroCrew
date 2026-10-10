# Change log

This is the Apple Engineering Control app's change log, built from the consolidation
round reports. Versions before 0.2.0 are not recorded in those reports; the package
as it stood before round 13 is described in r13-apple-team.md, not here.

## Unreleased: round-3 fixes (2026-10-08)

- Entry-skill folders renamed `library/skills/<id>` -> `library/skills/apple-<id>` (33 folders;
  `apple-security-review` already had the prefix). KiroCrew links every app skill flat at
  `~/.kiro/crew/skills/<folder>` and a later app's same-name folder replaces that link; the prefix keeps
  this app's links unique. Skill ids (front matter `name`, the registries, `check_kit.py`) are unchanged.
  `tools/apple_team.py` maps an id to its folder with `entry_folder()`, and `tests/verify_package.py`
  fails on an entry folder without the prefix. Mirrored in `_sources/apple-protocol-dormant/kit/app-kit`
  and resealed.
- Install doc: the `agent.apps_trusted` trust gate is set on the target machine at install.

## Unreleased: round-2 audit fixes (2026-10-08)

- All 101 reference cards are now loaded by at least one agent (42 were loaded by none); UI cards go to the
  platform engineers, the accessibility specialist and the UI/accessibility reviewer.
- `macos-engineer-ap` and `visionos-engineer-ap` load `swiftui-frontend`; every platform engineer loads
  `accessibility-localization`.
- Four new reference cards written for this package: `apple-hig-review`, `sf-symbols`, `onboarding-flows`
  (includes the launch screen) and `visionos-spatial-design`.
- Specialists auto-approve `@kirocrew-core/skill_search`, the read-only tool KiroCrew gives a spawned agent in
  place of its `skill://` resources.
- 12 kit tests that cannot run on Windows (symlink privilege, POSIX exec bit, POSIX path alias) are skipped
  there with the reason named; no other test changed.
- `evidence-traceability` names the shipped fallback first; `visual-quality` and `swiftui-frontend` name
  `scripts/frontend_contract.py`, `scripts/test_design.py` and their detail cards. Install doc: `apps_trusted`
  lives in `config.json` or its local overlay.
- The dormant Apple Protocol source moved out of the app root to `kirocrew_apps/_sources/apple-protocol-dormant/`, so
  `kirocrew app install` no longer copies it into the data home. `tools/library_seal.py` reads it through
  `DORMANT_DIR`, and `tests/verify_package.py` fails if a copy reappears inside the app.
- Reference cards carry a topic-specific description and a `## Concrete checks` section written for this
  package (UI cards also link the matching Human Interface Guidelines pages), replacing the shared template text.
- New `usability-testing` card for `ux-researcher-ap` (also interaction-designer and product-manager); agents
  plan and synthesize, a person runs every session.
- `ios-engineer-ap`, `ipados-engineer-ap`, `build-test-engineer-ap` and `ui-accessibility-reviewer-ap` load
  KiroCrew's built-in `ios-simulator-preview` skill; `verify_package.py` pins that only KiroCrew built-ins
  are named this way.

## 0.2.2: the conductor's one network exception (AP-20)

- R25, 2026-10-05; Luis said yes to AP-20. (source: integration-r10.md AP-20)
- The conductor's shell boundary now names its only network exception: for a pr_checks item,
  accept_eval.py makes its own fixed, read-only calls, `gh pr checks <pr> [--repo <repo>]` and, while the
  checks are pending, the `gh pr view <pr> [--repo <repo>] --json isDraft -q .isDraft` draft probe. The
  conductor still never runs gh or any other network command itself, and still asks Luis before any other
  network fetch. `permissions.network` stays false, the shell stays behind the approval gate.
- `tests/verify_package.py` checks both prompt lines exactly and that the prompt has one shell rule.

## 0.2.1: backend template shipped, release check asks before git status, exact design tokens

- R24 A4, 2026-10-05; edited in `apple-protocol-dormant/kit/app-kit` and mirrored byte for byte into `library/`, then resealed (a `postImportEdits` entry; the Mac import clears it, R14-X2.1). (source: integration-r10.md AP-6, KIT-3, KIT-16)
- `library/optional-backend/.env.example` now ships: a template with no secret, the one `.env*` name the seal lets through. `tools/library_seal.py` also reports dormant files that never reached `library/` (`mirror_missing`), refuses to reseal while any are missing, and `tests/verify_package.py` fails on them and on any other `.env*` file in `library/`. (AP-6)
- `scripts/release_preflight.py` runs its clean-checkout `git status` only with `--trust-repo`, as `inspect_repo.py` does; without it the check reports the checkout as unverified and blocks. Workflow 09, the submission runbook and `scripts/README.md` give the new command. (KIT-3)
- `scripts/generate_design_tokens.py` writes each token exactly (`repr`, not `:g`, which kept 6 significant digits). Today's tokens are integers, so `FBTokens.generated.swift` is unchanged. (KIT-16)

## 0.2.0: its own conductor, real tools and owner-only Apple actions

- Rounds 13 and 14; the reports date both 2026-10-02. (source: integration-r10.md)
- New `apple-engineering-control-conductor`: it explains the app, works in Teach me, Build with me or Execute and report, and dispatches through the work ledger and sessions. It has no write tool, and the architect no longer acts as the conductor. (source: r13-apple-team.md)
- The 32 specialists get role-scoped tool sets instead of `tools: []`, and their entry skills and two reference cards each as `skill://` resources. Reads are auto-approved; `write` and `shell` always ask. (source: r13-apple-team.md)
- Signing, notarization, uploads, device installs and Keychain commands are denied at the shell for every agent, and writes to credential paths (`~/.ssh`, `~/.aws`, Keychains, `.p8`, `.p12`, `.env` and similar) are denied. Round 14 also catches multi-line and upper-case commands, more `security`, `codesign`, `productbuild` and physical-device forms, and more credential paths. (source: r13-apple-team.md, r14-apple-se.md)
- `setup/session-folders.json` declares 34 folders: `Apple Engineering`, its `Conductor` folder and one per specialist. The vendored planner can also read the folder tree from stdin (`--existing -`). (source: r13-apple-team.md, r14-polish.md)
- `app.json` is generated at 0.2.0. It registers the `setup/session-folders` skill, declares the 20 `@` tools the agents mount, and says 33 agents (the Conductor and 32 specialists). (source: r13-apple-team.md, r14-apple-se.md)
- New `tools/apple_team.py` builds the agents, roster, policy, folders and `app.json` without git, and new `tools/library_seal.py` checks and reseals the sealed library. `library/SHA256SUMS.txt` now ships. (source: r13-apple-team.md)
- Library workflows, the submission runbook and the skills put sign, notarize, upload and device steps behind the owner's yes, and stop with NOT RUN off the Mac. (source: r13-apple-team.md)
- Kit scripts read and write UTF-8 and write LF, so `check_kit` and `verify_pack` pass on Windows. `review_source.py --apply` and `bootstrap_repo.py` fail closed on an integrated kit, `upgrade_report.py` says no baseline ships, `task_loop.py` fingerprints a failure by its error lines, `visual_review.py --record` resolves against `--repo`, and `reportlab` is pinned to 4.4.3. (source: r13-apple-team.md, r14-apple-se.md)
- New `mcp_pin.py` pins XcodeBuildMCP; its wrapper refuses to start until the binary hash is recorded on the Mac. (source: r14-apple-se.md)
- `tests/verify_package.py` no longer relies on bare `assert`s and also checks tools, deny lists, resources, folders, the conductor, the seal and generator drift. (source: r13-apple-team.md)
- README, AGENTS.md and the install guide describe the conductor, tools, folders, seal and acceptance gates; the README gains an operators row. (source: r13-apple-team.md, r14-apple-se.md)
