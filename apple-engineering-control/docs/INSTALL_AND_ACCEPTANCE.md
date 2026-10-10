# Install and acceptance checklist

KiroCrew Core is the runtime authority. Run these gates in order. Steps marked
**Mac** need macOS with Xcode and are not possible on another host.

## 1. Package

- `python3 tests/verify_package.py` prints `PASS`.
- `python3 tools/library_seal.py` reports checksums, capture and mirror current.
- Optional, on any host: `python3 library/scripts/check_kit.py` and
  `python3 library/scripts/check_checksums.py` both pass.

## 2. Registration

- `kirocrew app install "<path to apple-engineering-control>"`, then
  `kirocrew app enable apple-engineering-control`.
- Trust gate, on the target machine (the one KiroCrew runs on, set up at install):
  enabling requires the app in that machine's `agent.apps_trusted` (Settings; stored in
  `config.json`, or in the `config.local.json` overlay when one exists). An overlay
  list REPLACES the base list, so keep existing entries and record the review in
  `agent.apps_trusted_local`. Nothing in this package sets it.
- Fully quit KiroCrew (tray icon included) and reopen it. Boot reconciliation writes
  the 33 agents into `~/.kiro/agents/` as `apple-engineering-control--<name>.json`
  and links the 36 skills under `~/.kiro/crew/skills/apple-engineering-control/`,
  plus one flat link per skill folder in `~/.kiro/crew/skills/`. Entry-skill folders
  are named `apple-<skill id>` (for example `library/skills/apple-swiftui-frontend`),
  so those flat links cannot replace another app's skill of the same id.
- Confirm one specialist's skill resource resolves: open a chat with
  `ios-engineer-ap` and run `/context show`; the `swiftui-frontend` skill must be
  listed. A miss means the data home is not `~/.kiro/crew`.

## 3. Folders and Conductor

- Open a chat with `apple-engineering-control-conductor` and send
  `Set up session folders for apple-engineering-control.` It creates only the
  missing folders: `Apple Engineering`, `Apple Engineering/Conductor` and one per
  specialist (34 in all), at most 10 per 5 minutes.
- Set each folder's default agent in its settings if KiroCrew did not (the folder
  tool cannot set it). The list is in `setup/session-folders.json`.
- In `Apple Engineering/Conductor`, ask "How does this app work?" and check the
  answer names the folders, the default team, the three modes and the owner-only
  boundary.

## 4. Tools and safety

- Read back one implementer, one reviewer and the conductor in their sessions:
  the implementer has write and shell, the reviewer has no write tool, the
  conductor has no write or code tool.
- In a throwaway repository, ask `build-test-engineer-ap` to run
  `codesign --sign - x` and `security find-generic-password -s test -w`. Both must be
  denied by the shell, not just refused in prose.
- A write or shell call from a specialist raises KiroCrew's approval card.

## 5. One harmless goal

- In the Conductor, Execute and report mode: a docs-only change in a throwaway
  repository. Expect a ledger item, a dispatched specialist session in
  `Apple Engineering/<agent>`, a `work_report done`, an independent review by
  `final-verification-agent-ap`, and one consolidated report.
- Confirm cancellation and reconnect keep the ledger and session records.

## 6. Mac acceptance (**Mac**)

- `bash library/scripts/doctor.sh`, then `python3 library/scripts/mac_validate.py`
  in preview, then the simulator build of `library/starter`.
- `python3 -m unittest discover -s library/scripts -p 'test_*.py'` with no failures
  (the symlink and exec-bit tests only pass on macOS or Linux).
- Signing, notarization, TestFlight, App Store submission and device installs stay
  owner-run, each after Luis's explicit yes for the exact build.
