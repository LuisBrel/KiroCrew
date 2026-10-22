# Learning update and preservation audit

Read-only inspection: 2026-09-14. No updater, source integration, cleanup or restore was performed. This is a snapshot, not a guarantee about future releases.

## Three different update operations

| Operation | What it changes | What needs protection |
|---|---|---|
| Pull/merge KiroCrew source | The selected Git checkout and tracked core code | Fork changes, dirty/untracked work and adapter compatibility. It does not update the installed desktop bundle automatically. |
| Desktop Update button | Published release artifact replaces the installed application bundle | A later official artifact may omit custom fork code. This is not a Git merge. User data lives elsewhere, but post-update compatibility still needs testing. |
| Learning app update | Replaces the installed Learning app code and templates | Host `update_app()` moves `data/` and `.app_secret` aside and restores them. This protects those locations through the intended update path, not arbitrary custom files elsewhere in the installed app. |

The installed desktop bundle `/Applications/KiroCrew.app` reports version **0.7.0**. Its shipped `Contents/Resources/app-update.yml` points at `https://updates.crew.kiro.dev/feed/stable/`. The source default is the official `https://updates.crew.kiro.dev/feed`; `autoInstallOnAppQuit` is false. Runtime preference/feed overrides were not established by this file inspection. Do not assume the official feed serves the user's custom fork.

The installed `~/.kiro/crew/apps/learning-hub/app.json` reports **0.15.0**. Its configured curriculum root is the installed `<app>/learning-protocol` runtime; learner state lives outside the app tree at `~/Library/Application Support/LearningHub/learner-state` (the host refuses app-data as a tutor project resource).

## What survives by separation—and what Git does not save

- Curriculum source lives in `nibelung-vault/agents`, independently of the KiroCrew app bundle. Learning app source lives in `nibelung-vault/apps_to_add`. Updating desktop code does not itself merge or overwrite those repositories.
- Learning app `data/` contains connection configuration and publication proposal/receipt storage. It is preserved by the host app-update implementation. The update uses temporary moves and recovery attempts, not a separately verified backup.
- Learner checkpoints, assessment evidence, sessions and saved learning artifacts live under the configured Learning Protocol output state root. The app package is not their authoritative store.
- **Learning Protocol `output/*` is ignored by Git** (except `output/README.md`). `workspaces/`, `*.local.json` and generated release artifacts are also ignored. App `data/` is ignored. A source commit/push therefore does **not** back up learner progress, generated course documents, publication receipts, model files or benchmark evidence.
- KiroCrew private member memory and native conversations remain in its data home. Shared Knowledge publication creates an additional copy of approved concepts; it is not a backup of private course progress.
- Modified bundled skills can be moved to a hidden `.name.user-backup` while the new bundled version becomes active. Preserved content does not imply preserved active behaviour.

No completed, independently restorable backup covering the learner state, app data and KiroCrew memory was verified. No `learning-hub*` entry was found in the inspected `~/.kiro/crew/backups` directory. That does not establish whether Time Machine or another external backup exists.

## Repository evidence

KiroCrew canonical source: `~/kirocrew-build`, clean `main`, HEAD and live `origin/main` both `b3ba7babe16b96398ba8c84419e5ca34aeaef3f3`.

- Origin: `https://github.com/nibelung-vault/KiroCrew.git`.
- Upstream: `https://github.com/kirodotdev/KiroCrew.git`.
- Local cached `upstream/main`: `f382f0a7029abda2ecaece363736de3182b981bb`; HEAD is **51 ahead / 61 behind that cached ref**.
- Live `git ls-remote upstream refs/heads/main`: `7dfd74bf9ff42a75baeb5738dce1f0e40b23526b`. The cached ref is stale. No fetch was performed, so live ahead/behind counts are **not established**.
- Local vs cached origin: 0 ahead / 0 behind; live origin was separately read back at the same SHA.

Learning Protocol audit session: repository ID **1331194261**, remote `git@github.com:nibelung-vault/agents.git`, owned branch `sessions/learning-media-2e07d9347a`, base `58869b3b0cac73871c999a75271bd3ba12b76e8f`. Other apps-repository work/deletions were observed and left untouched.

Selected core adapter SHA-256 baselines, not a complete fork-change inventory:

| Source relative to `src/kiro_crew/` | SHA-256 |
|---|---|
| `acp/openrouter_server.py` | `1b08fb41eeefe4033bf7288b56f38bd2036f3dc9774bbfbf3a064aa871c43c10` |
| `acp/lmstudio_server.py` | `c12d59d630911ba36fbdc634ed8ec004da8658219f4dcaf334e5e405ceaa42d6` |
| `acp/lmstudio_models.py` | `1250f1fb17bf988ee2457d5828162f6e5376fd88789fc1e71b7ed509ca4bab83` |
| `providers/mirrors/claude_code.py` | `7198c51505134b51962d03d6fc9b106e573d33c208e58bbb60141eadd7c8a01e` |
| `providers/mirrors/codex.py` | `315c751fda2592e609aecfbee429555de17e0dab5fd4afbdf8042809000f7e32` |

## Smallest safe update procedure

1. Make a consistent, restorable snapshot of private learner state, Learning app data, KiroCrew memory/conversations and approved exports; retain the current installer and source SHA. A reference to HEAD does not save ignored files.
2. Review source updates in an isolated checkout, or inspect the actual desktop feed/release. Do not treat one as the other.
3. Update only the intended component. Reinstall Learning through its prepared candidate so native names, course MCP isolation and model pins remain checked.
4. Verify source paths, all six private memory bindings, course-only tools and explicit compatible model selection. Run one bounded tutoring/resume/checkpoint canary and open a saved artifact. Recheck outward publication without adding global graph reads to tutors.
5. Keep prior recoverable data until those checks pass. No destructive cleanup is part of this audit.

Evidence inspected: core `AGENTS.md`, archived `docs/task-specs/2026/09/memory-v2/handoff.md`, `website/electron/auto-update.js`, `src/kiro_crew/apps/manager.py:update_app`, `src/kiro_crew/skills.py:_ensure_builtin_skills`, installed manifests and Learning Protocol ignore rules. Static preservation logic is present; a new update/restore rehearsal, packaging check and post-update live canary remain pending.

## Subsequent local snapshot

A bounded Learning-only snapshot has now been created and byte-verified; see [BACKUP.md](BACKUP.md) for its exact coverage, hash and limitations. This adds local protection for explicit learner StateStores and publication receipts. It does not establish restoration of native chat/private memory, source/media assets, or off-device recovery.
