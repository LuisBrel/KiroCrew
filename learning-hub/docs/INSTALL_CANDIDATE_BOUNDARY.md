# Learning install-candidate boundary — 2026-09-18

## Corrected failure

The previous preparer used shutil.copytree with default symlink following. A
synthetic reproduction against exact source blob
`db0501dd4cfc0e2ff5ea7ccb5f6fa75368b57292` copied an external synthetic private
file into the install candidate through an app-source symlink. No real user
private file was accessed. That behavior is now refused before output creation.

## Preparation contract

The existing prepare_install.py interface and course mapping remain (nine courses since
round 2, when Cloud Computing was registered).
No additional app, dashboard or host writer is introduced. Since R13 the app also
ships two app agents (`APP_AGENTS` in `prepare_install.py`), each with a fixed,
non-course tool scope: `learning-hub-conductor` gets `@learning-hub:conductor`,
`thinking` and two KiroCrew folder grants, `@kirocrew-dashboard/chat_folder_tree`
and `@kirocrew-dashboard/chat_folder_create` (in both `tools` and `allowedTools`);
`learning-hub-study-coach` gets the `@learning-hub:conductor` server with five allowed
tools. A course tutor gets neither the conductor server nor the folder tools.

- Read a bounded source snapshot before creating the candidate: 8 MiB per file,
  80 MiB total, 5,000 entries. Source symlinks and special files are refused.
- Verify file identity during reads and recheck the captured source before use.
- Exclude private data, prior candidates, caches, dependencies and .env files.
  Also exclude the bundled protocol's `learning-protocol/input/` and its German
  morphology migration journal (`EXCLUDED_PATHS`, 2026-09-30): source-checkout
  authoring material the runtime never reads, and both exceed the file bound.
  `EXCLUDED_PATHS` also leaves out `learning-protocol/examples`,
  `learning-protocol/docs/history` and `learning-protocol/docs/reports`:
  source-checkout material, never runtime. (The vendored book-to-skill copy and its
  doc-assets exclusion were dropped in round 2.)
- `--tutor-knowledge-search` (opt-in, default off) adds the host's read-only
  `@kirocrew-core/local_knowledge_search` to every course tutor; without it every
  tutor stays on its own course server. See `docs/TUTOR_KNOWLEDGE_SEARCH.md`.
- Require every skill `app.json` declares to ship its `SKILL.md`, and a declared
  `skills/learning-protocol` to ship the bundled runtime it routes to.
- Write `python3` into every generated launch unless `--python` names another
  bare python launcher or an existing absolute interpreter path (fix-list F8).
  These exclusions are not a general-purpose secret scanner: reviewed source
  must never contain credentials in other files either.
- Require an existing, reviewed ambient MCP registry, even if its mcpServers
  object is empty. A missing registry is unknown, not proof of no ambient tools.
  Registry input is bounded to 1 MiB and 1,024 validated entries.
- Preflight the Learning identity, exact eleven declared agent paths (the nine course
  tutors plus the two app agents), all agent
  files, the fixed MCP entry point and the backend course-catalog dependency
  before copying anything. A candidate missing that catalog is refused rather
  than becoming restart-fragile after installation.
- Keep only each course's exact tools/allowedTools and reject unexpected resource,
  hook or ambient-MCP exposure. Preserve app permissions and UI entry.
- Replace ambient server definitions with disabled non-secret placeholders;
  never copy their commands, environment secrets or tokens into tutor specs.
- Require a fresh non-symlink output below the app's own data directory. Existing
  candidates are not overwritten. A write failure after initialization leaves
  .incomplete; candidates carrying that marker must never be installed.
- Retain source/output hashes in install-candidate-provenance.json. Exclude a
  previous copy of that receipt from the new input identity. Preserve executable
  file modes and fsync generated file contents before reporting completion.

A source receipt and an absent .incomplete marker are not authenticated runtime
approval. This is not an OS sandbox or a claim of safety under every adversarial
filesystem race. Prepare only from a reviewed, quiescent checkout; retain the
existing native isolation/admission checks after installation. The supplied
installed path is used to prepare launch arguments, not to install or write there.

On macOS, the preparer canonicalizes the system `/tmp` alias before checking
candidate containment. It still rejects a symlinked candidate data directory or
ambient registry; the alias does not relax the app-owned path boundary.

## Reproduced tests

Run from the repository root in the existing test environment:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  learning-hub/tests/test_install_snapshot.py \
  learning-hub/tests/test_eight_course_preparation.py
```

Observed on Python 3.13.5 / Linux: **49 passed in 0.19s**. This comprises 45 new
snapshot/negative-path tests and the four unchanged existing eight-course tests.
The actual preparer is exercised against temporary synthetic filesystem trees;
only its course vocabulary service is supplied by a test double. No live
KiroCrew instance, private member, learner record, ambient user configuration,
model or AWS account is touched by these tests.

Tested source blob: `abcd82aeb7e0d7a2408e747f6cfa65f1d27a3ce1`.
New test blob: `697a5f1e58f92576205f72efa913782f05e4db77`.
Unchanged compatibility test blob: `531d30938f68f38f21325156e3f757e0805129d0`.

Cases cover external/broken links, special files, size limits, missing or malformed
registry, privilege mismatches, complete preflight, stale receipts, output failures,
no overwrite, changed files during reading, executable modes and eight-course
launch isolation. The earlier whole-repository and historical test counts are
not asserted for this run. Full package rebuilds and live acceptance remain separate.

Use the existing TEAM_MODE_ROLLOUT and FAMILY_ADMISSION instructions before live
installation. A missing real ambient registry must be resolved by the owner;
do not manufacture an empty file merely to bypass the new preflight.
