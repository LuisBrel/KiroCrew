# Tools and their limits

Use Python 3.11+ for these utilities. Review dependencies, then optionally create a venv and install `scripts/requirements-checks.txt`. PyYAML is used only for local YAML syntax checks; the pin is a tested baseline, not a claim that it is the latest release. No script installs it automatically.

| Tool | Operation |
|---|---|
| `inspect_repo.py PATH` | Metadata/project discovery; Git status requires explicit `--trust-repo`; no build or remote writes |
| `bootstrap_repo.py new/attach --target PATH` | Dry-run adoption; explicit `--apply`; refuse conflicts |
| `install_client_skills.py --client ... --repo PATH` | Dry-run client-layout integration; never duplicate canonical bodies |
| `route_task.py TEXT` | Suggest skills and linked requirements/workflows |
| `generate_catalog.py [--check]` | Generate/check derived maps and coverage blocks from registries |
| `check_kit.py` | Config/metadata/link/coverage validation; not app compliance proof |
| `check_sources.py [--fetch --ids A01,A02]` | Offline freshness or public-page observations; never auto-mark semantic review |
| `run_checks.py PROFILE --repo PATH` | Preview allowlisted check; execution requires `--execute --trust-code` |
| `task_loop.py --repo PATH init/record/status ...` | Bounded checkpoint state; no autonomous model, retry or background work |
| `release_preflight.py --gates CANDIDATE --repo PATH --trust-repo` | Fail-closed local candidate/evidence checks; no publication. Without `--trust-repo` (pass it after reviewing the repo's git config and filters) the clean-checkout check is unverified and blocks |
| `mcp_server.sh [--show-pins] /ABS/REPO` | Opt-in Mac wrapper for already installed pinned XcodeBuildMCP; refuses to start unless `mcp_pin.py check` passes |
| `mcp_pin.py check/show --repo PATH --bin PATH` | Fail-closed pre-flight: reviewed version (bounded probe), recorded binary sha256, reviewed project profile in the repo |
| `doctor.sh`, `mac_build.sh` | Mac helpers; `mac_build.sh` now previews unless explicit execution/trust; see native runbook |
| `unit_economics.py` | Assumption calculator, not revenue forecast |
| `check_checksums.py` | Verify distributed file checksums before modifying the kit |

Profiles `kit` and `tools` test KIT_ROOT. `core` tests the supplied package, defaulting to the kit core only when REPO_ROOT equals KIT_ROOT; attached repositories must explicitly select their own package. `simulator-build`/`simulator-test` require a Mac, selected project/scheme and an explicit simulator ID for tests. Build/test commands execute repository/dependency code and are not made safe merely by being allowlisted.

Receipts/logs/task files are kept under target `.local/` and excluded from source snapshots. Hashes bind outputs to captured files; they cannot authenticate a human or protect against an agent modifying the checker itself. Client/OS permissions and independent review are separate controls.

Test suite:
```sh
python3 -m unittest discover -s scripts -p 'test_*.py' -v
python3 scripts/generate_catalog.py --check
python3 scripts/check_kit.py
swift test --package-path starter/FieldBriefCore
```

Optional sample-PDF generation uses additional dependencies in `requirements-dev.txt`; it is not required for app development or core kit validation. No network operation occurs by reading a Markdown skill. No tool in the kit performs a paid purchase, deployment, account acceptance or App Store upload.

## Additional v2.1 tools

| Tool | Behavior |
|---|---|
| `native_contract.py` | Static app unit/UI/project/CI invariants; not a compiler |
| `mac_validate.py doctor/generate/build/test` | Preview by default; explicit Mac execution/trust; no installs or publishing |
| `review_source.py` | Deliberate matching observation review; preview unless `--apply`; serialized registry update |
| `upgrade_report.py --old-kit PATH` | Read-only three-way v2 migration report; conflicts never overwritten; exits 3 when no baseline manifest ships (as in the app package) |

New receipts require nonzero passing test evidence, source and kit fingerprint stability, and current timestamps. Generated data under `.local` remains private/ignored. Committed evidence, source archives, custom build folders, link targets and executable bits participate in source fingerprints. Delivery checksums are expected to change after intentional edits; regenerate only for a reviewed new delivery, not to disguise mismatches.
