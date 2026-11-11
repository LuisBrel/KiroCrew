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
cd <kirocrew_apps checkout>/learning-hub && python -m pytest tests/ui -q -p no:cacheprovider
```

| UI suite | Result (2026-09-28) |
|---|---|

`learning-hub/ui` is zero-build (no package.json, vitest or TypeScript; see
`learning-hub/ui/README.md`); its UI tests run under pytest as above. Its
2026-09-28 vitest result (137 passed) is a dated record.
`research-studio` has no `ui/package.json`; its UI is covered by the pytest suite.

## Per-app checkers (every app's own gate)

Results are the 2026-09-28 observations unless marked otherwise; none was re-run
for this document. "Declares now" is read from `app.json` on 2026-10-08.

| App | Command | Result |
|---|---|---|
| software-engineering-control | `cd software-engineering-control && python3 tools/validate_kit.py && python3 tools/build_source_index.py --check && python3 -m pytest tests skills/ui-designer/tests -q` (needs **pyyaml** and **pytest**) | current 0.9.12 gate; the previous reference was the 2026-09-28 pre-fold check |
| learning-hub | see above | 191 passed |
| research-studio | see above | 351 passed |
| personal-crew | `python3 -m pytest personal-crew/tests -q -p no:cacheprovider` | NOT RUN here; no recorded result |
| pipeline-studio | `python3 -m pytest pipeline-studio/tests -q -p no:cacheprovider` | NOT RUN here; no recorded result |

A checker that prints **BLOCKED** for an item is reporting an unverified boundary, not
a pass. Read the item, not just the exit code.

### Manifest path integrity

Every path an `app.json` declares must resolve, in every discovered app: `agents/*`,
`skills/*/SKILL.md`, `sops/*`, `ui.entry` (relative to `ui/`), UI pages, session
controls, `backend.entryPoint`, `iconPath` and `iconPathDark`.
`tests/test_cross_app.py::test_every_path_app_json_names_exists` enforces it.

## Personal Crew (2026-11-11): green with these packages

The 42 "failures" that showed up under a bare `python3 -m pytest` were **missing
test dependencies**, not app bugs: `aiohttp` (panel routes), `jsonschema` (channel
contract fixtures), `playwright` (the page suite drives the local Google Chrome),
`pydantic` and `httpx` (Agent Core quarantine and the LLM client).

```sh
/opt/homebrew/bin/python3.13 -m venv /tmp/pc-tests
/tmp/pc-tests/bin/pip install pytest pyyaml aiohttp jsonschema playwright pydantic httpx
cd personal-crew && /tmp/pc-tests/bin/python -B -m pytest tests -q
```

Result: **1,196 passed, 6 skipped, 0 failed, 1,511 subtests passed** (2026-11-11).

Notes:
- `tests/browser` does **not** need `playwright install chromium`: its harness
  launches the local Chrome it finds (`/Applications/Google Chrome.app/...`), and
  `PC_TEST_CHROME` overrides it.
- Run the suite with the venv interpreter, not the system one, or the panel and
  browser suites fail on imports while everything else passes.

