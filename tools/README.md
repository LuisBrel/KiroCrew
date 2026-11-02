# tools

Repository-level tooling for kirocrew_apps. Each app carries its own scripts;
what lives here works across apps or on the repository itself. Their tests are
in the repository-root `tests/`, except `repository_retirement/`'s, which are in
`tools/repository_retirement/tests/`. Run everything from the repository root.

| Tool | Use it when | How |
|---|---|---|
| `prepare_team_modes.py` | Installing or updating venture-control, aws-operations, apple-engineering-control, learning-hub or software-engineering-control with the shared team-modes contract (`docs/shared-team-working-modes.md`). | `python3 tools/prepare_team_modes.py --apps-root . --app learning-hub` previews; add `--output-name <name>` to write `<app>/.team-candidates/<name>/`. Reads committed blobs only, so commit first. |
| `verify_single_venture.py` | Checking the venture-control source package before an install or release. | `python3 tools/verify_single_venture.py --root . --require-build`; add `--core-root <KiroCrew checkout>` to check the native handler contract. `verify-venture-suite.sh` wraps it. |
| `upstream_skill_check.py` + `upstream-sources.yaml` | Importing, refreshing or retiring third-party skill code: every import gets a registry entry. | `list` is offline. `check` and `report <id>` use the network: exit 0 current, 1 behind, 2 a lookup failed. Commit pins show as `commit-pin`. |
| `dashboard_api.py` | A person calls the local KiroCrew dashboard API by hand (IPv4 loopback only, one fresh token per request). No app uses it; it moved here from software-engineering-control on 2026-10-02. | `python3 tools/dashboard_api.py GET /api/agents`. It runs `kirocrew token`, so a person runs it, never an agent. Exit 0 ok, 2 usage, 3 no token, 4 the API refused. |
| `model-router.py` + `model-router-launch.sh` | Running the loopback Anthropic compatibility gateway used by the local Claude Code harness for the configured OpenRouter, DeepSeek, LM Studio and Local Models routes. | Install reviewed copies at `~/.local/bin/`, then restart the `com.luisbrel.model-router` LaunchAgent. The launcher hydrates provider keys from the login Keychain. LM Studio lifecycle checks that exactly one instance is resident at the requested context and uses authenticated v1 REST as a stale-CLI fallback; a fallback-loaded model is released after its last request. Qwen3.8 Flash Next is an exclusive 91 GB LM Studio route: it waits for active Local Models requests to finish, reserves exclusive memory, releases oMLX owners, then loads. Health is `GET http://127.0.0.1:8787/health`; it reports keys and bounds without printing secrets, plus active/waiting memory admissions. |
| `repository_retirement/retire.py` | Rebuilding AI-Venture's history from its recovery recipe. The other retirements are finished. | See [`repository_retirement/README.md`](repository_retirement/README.md). |

Tests (`tests/test_team_mode_projection.py` and `test_retire.py` build Git fixtures and take
several minutes each; on Windows two projection cases fail by design: no symlink privilege,
no executable bit):

```bash
python3 -B -m pytest -q -p no:cacheprovider tests
python3 -B -m pytest -q -p no:cacheprovider tools/repository_retirement/tests
```

The root tests also guard the repository docs: `tests/test_cross_app.py` checks
that every relative link in the root docs, `docs/*.md` and `docs/archive/**/*.md`
resolves and that the vendored Core folders' `CORE_LINKS.md` counts stay true;
`tests/test_portability.py` allow-lists machine paths in named dated records by
exact path (moving one means updating its `ALLOWED` key); and
`tests/test_session_folders.py` requires every app's `setup/` copy of
`docs/kirocrew-app-kit/session-folders/` files to be byte-identical to it and reads
`docs/schemas/session-folders.schema.json`. `docs/consolidation/` must stay at its path: venture-control's
tests and `repository_retirement/` read files there.
