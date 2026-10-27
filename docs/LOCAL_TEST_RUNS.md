# Running the app test suites locally

The app packages ship their own suites. They need an interpreter and a few
packages the system Python may not have, plus two environment values that are
not obvious. The commands below produced a fully green run on a macOS host on
2026-09-28; record the result you actually observe rather than assuming it.
The session journal of the runs that followed (2026-09-28 to 2026-10-02) is
archived at [`archive/LOCAL_TEST_RUNS_2026-09-28_journal.md`](archive/LOCAL_TEST_RUNS_2026-09-28_journal.md).

## Result observed (2026-09-28, not re-run since)

| Suite | Result |
|---|---|
| `learning-hub/tests` | **191 passed, 0 skipped, 0 failed** (188 before the stale-span fix) |
| `research-studio/tests` | **351 passed, 0 skipped, 0 failed** |

## Why the rig is shaped this way

- **Python 3.12, not 3.13.** The app loads the host package from the installed
  bundle, and that bundle's `numpy` is compiled for cp312. On 3.13 the import
  fails with `No module named 'numpy._core._multiarray_umath'`.
- **`PYTHONPATH` at the bundle's `site-packages`** so `import kiro_crew` resolves
  for the host-integration tests (11 learning-hub tests import it).
- **No `--forked` needed.** Both suites pass with the plain command.
- **`RS_CHROMIUM_PATH`** or the research-studio browser/UI tests skip.
- **`LEARNING_PROTOCOL_TEST_ROOT`** is only an override: since 2026-09-30 the
  Learning Protocol is bundled at `learning-hub/learning-protocol/` and the tests
  default to it.

## Commands (macOS)

```sh
cd <kirocrew_apps checkout>

# one-time: a 3.12 rig with the test packages (the venv is gitignored)
/opt/homebrew/opt/python@3.12/bin/python3.12 -m venv .venv-tests312
.venv-tests312/bin/pip install aiohttp pytest pytest-asyncio pypdf pyyaml playwright
.venv-tests312/bin/playwright install chromium

HOST=/Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend/lib/python3.12/site-packages
CHROME="$HOME/Library/Caches/ms-playwright/chromium-1243/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"

# learning-hub
PYTHONPATH="$HOST" .venv-tests312/bin/python -m pytest learning-hub/tests -q -p no:cacheprovider

# research-studio (Chromium is required, otherwise its browser tests skip)
PYTHONPATH="$HOST" RS_CHROMIUM_PATH="$CHROME" \
  .venv-tests312/bin/python -m pytest research-studio/tests -q -p no:cacheprovider
```

`research-studio/tests` also honours `pytest.ini` (`asyncio_mode = auto`); run it
from inside `research-studio/` if you want that config picked up automatically.

On Windows, the repository-root suite (`python -m pytest tests -q -p no:cacheprovider`)
has two cases in `tests/test_team_mode_projection.py` that fail by design: no
symlink privilege and no executable bit (see [`../tools/README.md`](../tools/README.md)).

## What a pass does not mean

These suites are source-level. They do not prove the app is installed, enabled,
reachable through the gateway, or accepted against a live model: an installed
copy can serve stale code until the host reloads it, and model-backed features
need a working provider. Keep source, installed and running evidence separate.

## UI suites

They need Node and each app's `ui/node_modules` (`node_modules/` is gitignored,
so commit nothing from them).

```sh
cd <kirocrew_apps checkout>/agentic-voice-crew-bridge/ui && npm test   # vitest run
cd <kirocrew_apps checkout>/venture-control/ui         && node --test tests/*.test.mjs
cd <kirocrew_apps checkout>/learning-hub && python -m pytest tests/ui -q -p no:cacheprovider
```

| UI suite | Result (2026-09-28) |
|---|---|
| `agentic-voice-crew-bridge/ui` (vitest, 1 file) | **24 passed, 0 failed** |
| `venture-control/ui` (node --test, 2 files) | **27 passed, 0 failed** |

`learning-hub/ui` is zero-build (no package.json, vitest or TypeScript; see
`learning-hub/ui/README.md`); its UI tests run under pytest as above. Its
2026-09-28 vitest result (137 passed) is a dated record. `aws-operations/ui` now
ships a `package.json` too; its suite has no recorded result here (NOT RUN).
`research-studio` has no `ui/package.json`; its UI is covered by the pytest suite.

## Per-app checkers (every app's own gate)

Results are the 2026-09-28 observations unless marked otherwise; none was re-run
for this document. "Declares now" is read from `app.json` on 2026-10-08.

| App | Command | Result |
|---|---|---|
| apple-engineering-control | `python3 apple-engineering-control/tests/verify_package.py` | PASS on 2026-09-28 at 32 agents, 35 skills, 16 workflows, 476 library files; declares now 33 agents, 36 skills, 16 SOPs (NOT RUN since) |
| aws-operations | `cd aws-operations && AWS_CANONICAL_SKILL=<estate skill> python3 scripts/verify_package.py` | PASS — 20 read-only service groups; canonical mirrors match |
| software-engineering-control | `cd software-engineering-control && python3 tools/validate_kit.py && python3 tools/check_agent_system_drift.py && python3 tools/build_source_index.py --check && python3 -m pytest tests skills/ui-designer/tests -q` (needs **pyyaml** and **pytest**) | current 0.9.12 gate; the previous reference was the 2026-09-28 pre-fold check |
| venture-control | `PYTHONPATH=venture-control pytest venture-control/tests` (3 aiohttp modules need the app's own deps) | 424 passed, 29 skipped |
| learning-hub | see above | 191 passed |
| research-studio | see above | 351 passed |
| agentic-voice-crew-bridge | `python3 agentic-voice-crew-bridge/scripts/verify_bridge_contract.py` | runs clean (exit 0) and reports one item as **BLOCKED**, not passed: no authoritative provider usage receipt, so cost and global cap enforcement are unavailable |
| personal-crew | `python3 -m pytest personal-crew/tests -q -p no:cacheprovider` | NOT RUN here; no recorded result |
| pipeline-studio | `python3 -m pytest pipeline-studio/tests -q -p no:cacheprovider` | NOT RUN here; no recorded result |

A checker that prints **BLOCKED** for an item is reporting an unverified boundary, not
a pass. Read the item, not just the exit code.

### Manifest path integrity

Every path an `app.json` declares must resolve, in every discovered app: `agents/*`,
`skills/*/SKILL.md`, `sops/*`, `ui.entry` (relative to `ui/`), UI pages, session
controls, `backend.entryPoint`, `iconPath` and `iconPathDark`.
`tests/test_cross_app.py::test_every_path_app_json_names_exists` enforces it.
