---
name: tdd
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests. Also holds the mutation-proof checks, removing a component or its tests, and the environment-dependent, async and fake-data-store test heuristics.
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.

Before naming tests, read the project's glossary (`GLOSSARY.md`) if there is one, so test and interface names use the project's own words. Follow any decision record (ADR) that covers the code you change.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines. When the project tests with pytest, [pytest.md](pytest.md) holds the fixture, isolation, parametrize, marker and exit-code rules. When the base is already red, [red-base.md](red-base.md) holds the no-new-failures proof; before driving a real frontend against a real backend, read [e2e-hard-safe.md](e2e-hard-safe.md).

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Test only at pre-agreed seams.** Before writing any test, write down the seams under test and confirm them with the user. No test is written at an unconfirmed seam. You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case.

Ask: "What's the public interface, and which seams should we test?"

When the shape of that interface is itself in question (how deep the module is, where the seam belongs, what the interface should expose), read the `codebase-design` skill for the vocabulary. It is the shared source of the module, interface, depth, seam, adapter, leverage and locality terms, and it is a reference to consult, not a session to run.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, or verifies through a side channel (querying the database instead of using the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological**: the assertion recomputes the expected value the way the code does (`expect(add(a, b)).toBe(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactoring is not part of the loop.** It belongs to the review stage (see the `code-review` skill), not the red → green implementation cycle.
- **When a bug is proven but its fix is deferred (needs a design decision, out of scope), pin it with a test that asserts the CORRECT post-fix behaviour, never the buggy one.** Mark it `@pytest.mark.xfail(strict=True, raises=AssertionError, reason="<issue> open: <file:line>")` (long form of the reason: `"#<id> open: <root cause>, <file>:<line>"`): strict turns an unexpected pass into a failure so the fixer must remove the marker, and `raises=` makes a setup error, import error or renamed function fail loudly instead of hiding as xfailed. Call the production guards with their real signatures and keyword arguments (a TypeError would otherwise become a fake expected failure) and run the file with `-rx` to read that the xfail is your assertion.
- Prove it turns red once fixed: in a scratch copy simulate the fix and expect `[XPASS(strict)] ... 1 failed`, then confirm `git status --short` is clean. Commit as a NEW commit by pathspec (never amend a merged one) whose message names the commit that pinned the bug, says the test now asserts the correct behaviour and that the marker goes with the fix. When an old test asserts the bug as if it were correct, replace that assertion with the exact new behaviour in the same commit instead of deleting it; list the item as open for the owner with options, estimate, risk and your recommendation.

## Mutation-proof checks

- **When a mutation run selects a named test, do not trust exit 0 until the output proves that exact test ran.**
  Node and pytest selectors can match nothing yet return a plausible green summary; assert the test name is on
  a result line before scoring the mutant.
- **When applying a mutation, do not run its test until the harness proves the source bytes changed exactly once.**
  Inline `python -c` through PowerShell and mismatched line-ending anchors can fail before changing the file while
  a later test still prints green. Use a real script and assert the substitution count plus the post-write bytes.
- **When a mutation harness reports results, do not omit its baseline verdict.**
  Run the unchanged baseline first and refuse to score mutants unless it exits 0. Otherwise every mutant can inherit
  the same unrelated failure and be falsely reported as killed; print the baseline command and result first.

- **When you write mutants, make one per rule the tests claim to guard, each the smallest edit a plausible wrong change would make** (drop the guard, re-raise inside an isolation `except`, do the forbidden write in the suppressed branch, flip a default such as `"ENABLED"` to `"DISABLED"`, `<=` to `<` at a boundary, drop `.clip(lower=0)`). One rule per mutant, so a KILLED verdict points at one part. Keep the specs in a JSON file, never in PowerShell strings (backtick escapes and a literal `\n` silently give a spec that matches nothing); mutate production code, never the test; copy `old` from the file's real line endings (a multi-line `old` does not match a CRLF file: keep it to one line, and a CRLF target needs CRLF in the replacement or the count check fails). An equivalent mutant (no behaviour change) survives legitimately: replace it, never count it killed and never weaken the test.
- **When a mutation run is killed or times out partway, the file stays mutated.** Restore from the byte backup or the script's journal, never with `git stash` or `git checkout` in a shared tree, and compare `git diff --stat` with the pre-batch snapshot before any commit. Run mutants serially, set the outer cap above ids x per-mutant timeout, and never commit or run other suites in that tree meanwhile. In a shared tree mutate a scratch copy that the tests import (sandbox `src` first on `PYTHONPATH`; if every mutant survives, the tests are importing the installed package instead) or only files you own: the restore writes back the snapshot taken before that mutation and would overwrite a sibling's concurrent edit. When a module is vendored in two places, mutate the copy under test.
- A mutant that hangs shows as TIMEOUT: check it is the rule breaking, not an unrelated hang. Set `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`: a mutant and its restore can share size and modification-time second, so a cached `.pyc` of the mutant can outlive the restore.
- **When a mutant hangs in a test whose fixture teardown waits on a lock, do not count on a thread-method per-test timeout.** It does not fire once the test has already failed and its teardown blocks; only the outer process cap catches it, and the log holds just the `F`. Take fixture locks with `acquire(timeout=...)` and raise, and expect a mutant that moves work onto the calling thread (`run()` for `start()`) to deadlock a non-reentrant lock: report it as hung, detected by timeout.

## Removing a component or its tests

- **When deleting a package, module or feature that looks unused, do not rest on "disabled" or "unbundled".** Prove isolation first:
  1. Inventory every dependency (registries, build manifests, loaders, direct and dynamic imports, permissions, scripts, tests, baselines, e2e specs, docs) with a text-only reference scan (skip binaries, zips, files over 2 MB, node_modules, .git); a name is safe only when nothing but itself references it.
  2. Split target-only tests from consumer tests that merely compare against it, and refactor the consumers first so surviving behavior keeps its coverage.
  3. Holdout: move the target outside the repo (or rename it reversibly), exclude only its own tests (collection errors are expected), run the consumer, import and sibling suites, then restore it and verify the tree is unchanged. Without git, run the same ops on a twin copy and compare failing test NAMES, not counts.
  4. Delete the target, its tests and scripts, and update registries, packaging, permissions, baselines, e2e specs and docs in one change. Rescan for 0 live references, run the targeted and broad suites, stage explicit pathspecs, and list deletions with `git diff --cached --name-only --diff-filter=D` (globs no longer find them).
- **When a change deletes, renames or moves tests, do not let a test id vanish unaccounted.** Collect the base BEFORE editing, in a detached worktree: `python -B -m pytest --collect-only -q -o cache_dir=<scratch>` (`-q` once, hard timeout, output redirected to a log). Keep a TSV `step<TAB>id<TAB>reason<TAB>status` with one row per removed full id (parameters included), added in the step that removes it, plus the renames. Collect head the same way and diff the id sets (a Python set difference; no helper was found on disk): every missing id needs a row, no row may still be collected, and a file that errors at collection contributes zero ids, so compare the error sets too. Report one line: `collect-only 5872 -> 5819: 112 removed (all mapped), 2 renamed, 61 added`.
- **When porting tests between repos with path rewrites, do not keep an assert that became a self-comparison** (`src == dist` turns into `x == x` and passes forever). Count asserts by AST before and after, grep by hand for what the scan misses (helpers whose two paths now resolve to one file, parametrize pairs now equal), retire each true one with a one-line reason, and keep a ledger row per file with `before == after + retired`. Never keep a tautology to match counts.

## Test heuristics

### Environment-dependent tests

- **Host package missing: skip precisely, then run the tests for real elsewhere.** When tests import a host package that exists only in the interpreter an application bundles for itself:
  1. Baseline under system Python to a log. Confirm every failure is ONLY `ModuleNotFoundError: No module named '<pkg>'` (count the distinct `E ` lines). Any other error is a real failure: leave it.
  2. Add the flag to the project's existing host-capability helper (`host_caps.py`, `conftest.py`), not a parallel one. Never skip on platform, env vars or any other import error: catching `ImportError` broadly turns a broken host into a silent skip.
     ```python
     def pkg_missing():
         try:
             importlib.import_module("pkg")
         except ModuleNotFoundError as exc:
             if exc.name == "pkg":
                 return True
             raise          # a dependency missing INSIDE pkg must fail, not skip
         return False

     def requires_pkg():
         return unittest.skipIf(pkg_missing(), "<Host> host package not importable")
     ```
     Decorate only the baseline-failing tests (or the whole module if every test needs the package).
  3. Test the flag red-first by monkeypatching `importlib.import_module`: present -> False; `ModuleNotFoundError(name='pkg')` -> True; `name='other_dep'` -> raises; plain `ImportError` -> raises. Then mutation-check it (drop the `exc.name` check, catch `ImportError`, return True on any error): every mutant must be caught.
  4. Add a runner script in the project's tests/tools folder. Interpreter order: `--python` flag, env var, platform default under LOCALAPPDATA (never a hardcoded user name). It exits 2 if the package is not importable there (so a green run proves the skip did not fire), runs with `-B`, `PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider` and `--basetemp` outside the install, takes `--pytest-site <dir>` prepended to `PYTHONPATH` (never pip-install into the host), falls back to `-m unittest`, and runs under a hard timeout.
  5. Prove it read-only: hash-snapshot the RESOLVED install dirs before and after the runner (a `current` junction may not be walked); expect `added=0 changed=0 removed=0`. The interpreter can also write `__pycache__` into the project's own test dir, so check there too.
  6. Proof set: system-Python run shows N skips with the reason and no NEW failure names against the baseline (compare names, not counts: subtests make failing ids exceed decorated tests); the runner's summary with 0 skips; the flag test red then green; the snapshot diff at zero.

- **Optional-dependency fallback: induce the missing capability, do not rely on the host.** When a fallback test passes or fails only because of the machine's installed packages, OS data or runtime capabilities (timezone data, an optional import):
  1. Define both outcomes explicitly: the normal-capability result and the fallback result, including any warning, fixed value or error contract.
  2. Inject the missing capability at the narrowest production seam: patch the function-local import, module lookup or capability probe the production code really uses (patching an already-imported symbol leaves a function-local import untouched). Scope it to one test with an auto-restoring mechanism (monkeypatch or a scoped fixture); raw `sys.modules` edits leak into later tests.
  3. Add a normal-path control test and skip only that control, and only when the host genuinely cannot supply the capability. The fallback test must run everywhere: never use a skip to hide the fallback branch.
  4. Assert observable behavior (including diagnostics), not that an internal branch executed. Do not infer fallback coverage from a package being present or absent on this host: an upgrade reverses it with no code change. Run the focused file and the relevant suite and record exit codes and summaries.

- **Live-cache real-data test fails by a small gap that passed in your run: rule out input drift before touching src.** When a test reads a live, externally synced cache and `report + unmatched + excluded != source total` (or parity is off by a few units), a sync may have rewritten a same-named file between two reads in one test.
  1. Capture the failing assertion tuple; list the globbed files by LastWriteTime/sha against the failing run's time; rebuild the source now and diff per key against the earlier output (`fillna` blank key parts first, or NaN keys drop silently). A key on both tabs, or excluded and counted = a real double count: fix src. A key on one tab whose value differs between the two reads = input drift: fix the test, not src.
  2. Reconcile against what each source returned in the SAME build (keep each per-source frame on the build result). For other real-data tests that read the cache more than once, add a `conftest.py` fixture that copies only the globbed files to `tmp_path` once per test and points the config/env var at the copy; assert the source read the frozen dir (a missed pattern silently falls back to the live path).
  3. Prove it: a synthetic test whose second read returns different values must fail on the old design and pass on the new; a negative control (drop one Unmatched row) must still fail. Never widen the tolerance to make the race pass; remove the second read.

- **Stray folders in the real home after a run: look for a test that clears the profile variables.** Grep the tests for removals of `APPDATA`, `USERPROFILE` or `HOME` (`delenv`, `environ.pop`, `clear=True`): production code then falls back to the home folder and creates its own folder there (on Windows `Path.home()` reads `USERPROFILE`, so set it in a fake-home harness, not only `HOME`). Prove the leak with a before/after snapshot (name, size, modification time) of the real locations around one full run, then a fake-home run of the offending test that fails on the pre-fix commit and passes after. Fix it test-side, and do not delete the stray folders unless told to.

### A full suite that cannot finish

- **When a memory watchdog kills a full run, find the culprit from the run's own progress.** Count the result characters in the killed log, map that index to a node id in a `--collect-only -q` list taken from the same tree, and run that file alone in both trees. Passing alone in both means it is order-dependent and already on the base: report it, do not fix it unless it is in scope.
- **When one `--deselect` only moves the runaway to the next test in the same file, `--ignore` the whole file in both runs** and run that file on its own, separately, in both trees.
- **When the suite still cannot finish in one process, split it at the same files in both trees** and run the parts one after the other; compare failures by node id from `-rfE` lines. A stored baseline list is evidence only when its size matches what the unchanged base really fails on this machine.

#### Tests must not reach real credentials or live services

- When unit tests can launch a real auth CLI (an SSO or cloud-credentials helper) or read a real credential file (cookie jar, token cache), do not patch only the reported call sites: the next caller is unguarded. Add ONE suite-wide autouse tripwire in the existing isolation layer that intercepts at the shared layer (process spawn and `open` of the resolved real path), matching the binary by basename with and without `.exe` and the file by resolved path under the REAL home (capture the real home before fixtures redirect HOME or USERPROFILE).
- Order: map every spawn site and reader (grep source files only); run every pytest child with the binary's PATH entry removed while you work (never run the binary to test it); write the red test first (a recorder below the seams asserting no real argv and no real path open); prove it red on unmodified main in `git worktree add --detach <tmp> main`; then build the guard.
- To find hidden dependents, temporarily make the guard error at teardown for any test that hit it and collect the nodeids (name-pattern file list plus a symbol grep, e2e/integration markers excluded). Fix each inside the test with an explicit monkeypatch of the seam; typical offenders mint a real token or run a live "control" check that passes only because the developer is signed in. Touch production code only if the seam cannot be patched.
- Final mode is fake absence (spawn raises `FileNotFoundError`, the file reads as absent) so code takes its not-installed branch; a guard that raises breaks tests that legitimately tolerate absence. List the blocked calls in `pytest_terminal_summary`.
- When a unit test changes result with login state, network or test order, fix it with a scoped fixture or transport stub at the narrowest outbound seam (process-global caches hide the call after another test warms them). Do not solve it with skips or a blanket mock, and keep opt-in integration tests running against their own fake boundary.

### Async tests

- **Replace timing sleeps with lifecycle signals.** When an async test waits for a task to become terminal and then `sleep`s before asserting callback effects, persisted state or queued work:
  1. Re-read current source (search by test and helper names, not issue line numbers; if the cited precedent or line locations do not match, re-derive the fix from current code). Name what the assertion needs: task completion, callback completion, persistence or queue insertion. A terminal task state does not prove its `on_done` callback, persistence or follow-up turn has finished.
  2. Search the same module for an established synchronization helper, event, predicate wait or checkpoint protocol and reuse the narrowest signal that gives the stronger guarantee; keep generic terminal-state waits where they remain valid. Trace the call sequence before restructuring around a cited helper that may not fit the lifecycle.
  3. Check whether the reported site is already fixed differently on current main and find the other sites with the same race shape. Remove a helper only if it is dead and removal is in scope.
  4. Run a syntax check, the changed file and the edited tests by explicit node ID (redirect output to a file before reading the exit code, so a pipe cannot hide it). A compile check is not behavioral validation.
  5. Review the diff: a synchronization fix removes arbitrary timing. A larger timeout or a broad retry is not causal synchronization.

- **Cancelled or interrupted async jobs must not inherit stale run state.** When a scheduler or worker records an aborted run as success or failure, reuses an earlier error message, or loses its execution timestamp after shutdown:
  1. Trace state init, callback, cancellation and exception handlers, `finally`, persistence and startup reconciliation. `asyncio.CancelledError` normally bypasses `except Exception`, and a graceful shutdown can cancel a task without setting the app's user-cancel flag: verify which flags each path really sets.
  2. Scope per-run fields (status, error/summary, timestamps, failure or dedup hashes) to one run and reset them before invoking the callback. Stale error text feeds both displayed history and alert dedup.
  3. Give a callback cancelled before it reports a result an explicit outcome (interrupted) instead of a generic non-success fallback, and persist run metadata before state is merged or saved. Leave intentional timeout and retry behavior alone, and keep consumer changes out of scope unless the new outcome breaks an existing status contract.
  4. Regression test: seed a prior error and timestamp, make the callback raise `asyncio.CancelledError` without the explicit-cancel flag, then assert a new interrupted record, no inherited error text and updated metadata. Mutation-check it by removing the reset or the outcome mapping; run adjacent cancellation/history tests and the static checks.

- **A test that awaits a deliberately never-settling fake (a parked fetch, timer or promise) must carry its own deadline.** When the implementation under test is wrong, the assertion otherwise awaits forever and the runner hangs instead of failing. Race the call against a short timeout that throws a message naming the missing behaviour ("expected refusal never arrived"), and clean up timers, deferred tasks and mock handles so the deadline leaves no open handles or unhandled rejections.
- Prove it bites: remove or invert the guard and confirm the test turns red quickly through its own assertion, not through the process timeout (`node --test` has no useful default per-test timeout; the process cap is only a slow backstop). When timing itself is under test, use fake time or a controlled deferred object, not a tight real-time deadline.

### Fakes must return what the real client returns

- **A fake data store must model the real readback type.** When code reads records back, changes them and serializes them into an audit event, a log line or a response, and the real client returns numbers (or dates, or binary values) as a special type, make the test double return that type for every stored field, nested ones included: a fake that returns plain integers hides the failure. Add a regression where a write copies a stored record into an audit or event payload, asserting both the stored state and a successful response; prove it bites by removing the encoder and seeing the serialization error. Use the project's one encoder at every serialization boundary, including bare `json.dumps` calls in audit and logging paths. A write can succeed before the audit step fails, leaving an error response for a change that already happened and may be retried. Not: Do not paper over it with `default=str`: it hides schema mistakes and changes numeric meaning. Do not run a live probe against production data without separate authorisation, an isolated synthetic key and a cleanup path.

## More lessons for this topic

The general coding lessons are in the `coding-lessons` skill (`~/.kiro/crew/skills/software-engineering-control/coding-lessons/SKILL.md`). Read it before acting on this skill's topic.
