---
name: diagnosing-bugs
description: Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throwing/failing/slow. Also covers test pollution and unexpected path writes (write-guard "BLOCKED" failures in a fresh checkout), a test that passes alone but fails in the full run, and a serverless function that times out with no error text.
---

# Diagnosing Bugs

A discipline for hard bugs. Skip phases only when explicitly justified.

Before digging in, read the project's glossary (`GLOSSARY.md`) if there is one, to learn how the modules fit together. Read any decision record (ADR) that covers the code in question.

## Redact

This skill has you show commands, outputs and captured artifacts. **Redact every secret first**: write `<REDACTED>` in its place. Build loops against env vars, so the credential stays in the environment rather than in what you show. Captured artifacts carry auth headers: quote only the lines that carry the signal.

If the redacted output is not enough to diagnose the bug, say so and ask the user.

## Phase 1: Build a feedback loop

**This is the skill.** Everything else is mechanical. If you have a **tight** pass/fail signal for the bug (one that goes red on _this_ bug), you will find the cause; bisection, hypothesis-testing, and instrumentation all just consume it. If you don't have one, no amount of staring at code will save you.

Spend disproportionate effort here. **Be aggressive. Be creative. Refuse to give up.**

### Ways to construct one, in roughly this order

1. **Failing test** at whatever seam reaches the bug: unit, integration, e2e.
2. **Curl / HTTP script** against a running dev server.
3. **CLI invocation** with a fixture input, diffing stdout against a known-good snapshot.
4. **Headless browser script** (Playwright / Puppeteer) that drives the UI and asserts on DOM/console/network.
5. **Replay a captured trace.** Save a real network request / payload / event log to disk; replay it through the code path in isolation.
6. **Throwaway harness.** Spin up a minimal subset of the system (one service, mocked deps) that exercises the bug code path with a single function call.
7. **Property / fuzz loop.** If the bug is "sometimes wrong output", run 1000 random inputs and look for the failure mode.
8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat" so you can `git bisect run` it.
9. **Differential loop.** Run the same input through old-version vs new-version (or two configs) and diff outputs.
10. **HITL script.** Last resort. If a human must click, drive _them_ with a small throwaway script that prompts each step and records their answers (no template is saved in this skill's `scripts/`), so the loop is still structured. Captured output feeds back to you.

Build the right feedback loop, and the bug is 90% fixed.

### Tighten the loop

Treat the loop as a product. Once you have _a_ loop, **tighten** it:

- Can I make it faster? (Cache setup, skip unrelated init, narrow the test scope.)
- Can I make the signal sharper? (Assert on the specific symptom, not "didn't crash".)
- Can I make it more deterministic? (Pin time, seed RNG, isolate filesystem, freeze network.)

A 30-second flaky loop is barely better than no loop; a 2-second deterministic one is tight, a debugging superpower.

### Non-deterministic bugs

The goal is not a clean repro but a **higher reproduction rate**. Loop the trigger 100×, parallelise, add stress, narrow timing windows, inject sleeps. A 50%-flake bug is debuggable; 1% is not, so keep raising the rate until it's debuggable.

### When you genuinely cannot build a loop

Stop and say so explicitly. List what you tried. Ask the user for: (a) access to whatever environment reproduces it, (b) a redacted captured artifact (HAR file, log dump, core dump, screen recording with timestamps), or (c) permission to add temporary production instrumentation. Do **not** proceed to hypothesise without a loop.

### Completion criterion: a tight loop that goes red

Phase 1 is done when the loop is **tight** and **red-capable**: you can name **one command** (a script path, a test invocation, a curl) that you have **already run at least once** (show the invocation and its output, redacted), and that is:

- [ ] **Red-capable**: it drives the actual bug code path and asserts the **user's exact symptom**, so it can go red on this bug and green once fixed. Not "runs without erroring"; it must be able to _catch this specific bug_.
- [ ] **Deterministic**: same verdict every run (flaky bugs: a pinned, high reproduction rate, per above).
- [ ] **Fast**: seconds, not minutes.
- [ ] **Agent-runnable**: you can run it unattended; a human in the loop only via the structured prompt script of item 10.

If you catch yourself reading code to build a theory before this command exists, **stop: jumping straight to a hypothesis is the exact failure this skill prevents.** No red-capable command, no Phase 2.

## Phase 2: Reproduce + minimise

Run the loop. Watch it go red as the bug appears.

Confirm:

- [ ] The loop produces the failure mode the **user** described, not a different failure that happens to be nearby. Wrong bug = wrong fix.
- [ ] The failure is reproducible across multiple runs (or, for non-deterministic bugs, reproducible at a high enough rate to debug against).
- [ ] You have captured the exact symptom (error message, wrong output, slow timing) so later phases can verify the fix actually addresses it.

### Minimise

Once it's red, shrink the repro to the **smallest scenario that still goes red**. Cut inputs, callers, config, data, and steps **one at a time**, re-running the loop after each cut, and keep only what's load-bearing for the failure.

Why bother: a minimal repro shrinks the hypothesis space in Phase 3 (fewer moving parts left to suspect) and becomes the clean regression test in Phase 5.

Done when **every remaining element is load-bearing**: removing any one of them makes the loop go green.

Do not proceed until you have reproduced **and** minimised.

## Phase 3: Hypothesise

Generate **3–5 ranked hypotheses** before testing any of them. Single-hypothesis generation anchors on the first plausible idea.

Each hypothesis must be **falsifiable**: state the prediction it makes.

> Format: "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse."

If you cannot state the prediction, the hypothesis is a vibe: discard or sharpen it.

**Show the ranked list to the user before testing.** They often have domain knowledge that re-ranks instantly ("we just deployed a change to #3"), or know hypotheses they've already ruled out. Cheap checkpoint, big time saver. Don't block on it; proceed with your ranking if the user is AFK.

## Phase 4: Instrument

Each probe must map to a specific prediction from Phase 3. **Change one variable at a time.**

Tool preference:

1. **Debugger / REPL inspection** if the env supports it. One breakpoint beats ten logs.
2. **Targeted logs** at the boundaries that distinguish hypotheses.
3. Never "log everything and grep".

**Tag every debug log** with a unique prefix, e.g. `[DEBUG-a4f2]`. Cleanup at the end becomes a single grep. Untagged logs survive; tagged logs die.

**Perf branch.** For performance regressions, logs are usually wrong. Instead: establish a baseline measurement (timing harness, `performance.now()`, profiler, query plan), then bisect. Measure first, fix second.

## Phase 5: Fix + regression test

Write the regression test **before the fix**, but only if there is a **correct seam** for it.

A correct seam is one where the test exercises the **real bug pattern** as it occurs at the call site. If the only available seam is too shallow (single-caller test when the bug needs multiple callers, unit test that can't replicate the chain that triggered the bug), a regression test there gives false confidence.

**If no correct seam exists, that itself is the finding.** Note it. The codebase architecture is preventing the bug from being locked down. Flag this for the next phase.

If a correct seam exists, write the failing test at that seam, watch it fail, fix, watch it pass (`tdd` § Rules of the loop), then re-run the Phase 1 feedback loop against the original (un-minimised) scenario.

## Phase 6: Cleanup

Required before declaring done:

- [ ] Original repro no longer reproduces (re-run the Phase 1 loop)
- [ ] Regression test passes (or absence of seam is documented)
- [ ] All `[DEBUG-...]` instrumentation removed (`grep` the prefix)
- [ ] Throwaway prototypes deleted (or moved to a clearly-marked debug location)
- [ ] The hypothesis that turned out correct is stated in the commit / PR message, so the next debugger learns

## Special case: test pollution and unexpected path writes

Symptom: tests pass in the developer's main checkout but fail in a fresh checkout or clean worktree with a write-guard message such as `BLOCKED: a test tried to create ...` or `... real data directory`; or a test reports routes or plugins missing (a false 404) because the app factory hit the guard half-way through startup.

**Green on the dev machine proves nothing here.** The folders already exist there, so the `mkdir` never fires. Reproduce and verify in a fresh worktree.

1. **Cluster the failures by blocked path** from a full-run JUnit XML (`python scripts/junit_blocked_paths.py <junit.xml> --anchor <DATA_ROOT_NAME>`). A few paths usually explain most of the red tests; note which modules hit each. The script is `scripts/junit_blocked_paths.py` in this skill (`--marker REGEX` replaces the default guard-message regex `real data directory|BLOCKED`, `--top N` the 25 paths listed); the tracer below was never saved.
2. **Work in a throwaway worktree** (`git worktree add --detach <tmp> main`), never the main checkout: the tracer lets real writes happen by default.
3. **Trace the writes.** Run the entry point the failing tests use (app factory, package loader, helper) from the worktree root under a small tracer that wraps `os.mkdir` and `open` for paths containing `<DATA_ROOT_NAME>` and prints the last ~4 repo frames per operation and sub-path. Run once without blocking: blocking can abort the target early and hide later writes.
4. **Sort each creator:** created during app or package startup (hits every test that builds the app; fix in the shared app/client fixture); created by one helper such as an export service or browser-profile folder (module-level `autouse` fixture in the tests that call it); or a genuine production defect (only after checking the eager `mkdir` is not load-bearing for other writers; if it is, keep it and fix the tests).
5. **Prefer the test-side fix the guard prescribes**, usually an existing isolated-data-root fixture, added as a dependency of the shared fixture. Module- and session-scoped fixtures that call the app factory are not reached by a function-scoped isolation fixture: give them their own root (`tmp_path_factory`, or set the env var first). When scripting edits over many files, parse with `ast`, insert after the last import node, keep each file's line endings, and re-parse before writing.
6. **Verify in the fresh worktree:** run each previously failing file once with a hard per-file timeout, run the other consumers of the shared fixture and compare counts, then list the data root: it should hold only what was tracked there. Delete empty folders the probe created.

Traps: `os.makedirs` and `Path.mkdir` both end in `os.mkdir`, so a `parents=True` call shows several sub-paths; if you point the data-root env var at a temp folder, change the tracer's match to that folder; writes from C extensions or subprocesses are invisible to a Python-level tracer; a test that fails only in the full suite and passes alone is order pollution, a different problem (next section). Never widen the guard or allowlist the real path to make tests pass: isolate the tests. State the cause in the commit: which code creates which folder, and why the main checkout hid it.

## Special case: order pollution

Symptom: a test passes alone, or in its own file, and fails when the whole suite
runs in one process; or it fails differently in two environments (a live call in
one, a missing file in the other) because an earlier test left state behind.

1. **Confirm both runs** with output redirected to a log and random ordering off:
   the target alone is green, the full run is red. Record both summary lines.
2. **Shrink the set of earlier files.** Take the collection order
   (`--collect-only -q`), keep the files that run before the target, and halve or
   delta-debug that list until the smallest set still turns the target red. Use
   file subsets, never repeated full runs. The answer can be a pair: a file that
   changes state plus one that only imports something during collection. Drop to
   node ids once a single file is left.
3. **Probe, do not guess.** A throwaway plugin or test prints, at the target's
   setup, the `id()` of the suspect module, whether it is in `sys.modules`, and
   the attributes the target patches, with and without the polluter. Usual
   causes: a `sys.modules` entry removed or replaced and never restored (the
   target then patches an orphaned module object while the code imports a fresh
   one), a fake module left installed, a module-level cache or environment
   variable never reset, a root-logger handler added at import.
4. **Fix at the cause, test-side.** `monkeypatch.setitem` or `delitem` for
   `sys.modules`, `importlib.import_module` instead of a stale
   `from package import module`, a reset in teardown. Never loosen the assertion;
   leave production code alone.
5. **Guard the class.** An autouse fixture that fails any test leaving that state
   changed (or opening a non-loopback socket), with a clear message and an opt-in
   marker for tests that need it. Prove the guard by putting one leak back: the
   target must turn red with the guard's message.
6. **Prove the fix:** the minimal order is red on the base and green on the fix,
   and the documented full-suite command passes in a clean clone.

## Special case: a serverless function that times out

Symptom: the platform's error count rises but the logs hold no error text, or a
function sometimes runs until its time limit.

- **A timeout leaves no stack trace.** Search the platform's per-invocation
  report line for its timeout status (on AWS Lambda, `Status: timeout` in the
  `REPORT` line), take the request id from it, and read the last log line before
  the silence: that is the call it waited on.
- **Prove the filter can match.** Before saying "no timeouts since", run the same
  filter over a window known to hold one.
- **Count the hidden retries.** An SDK client with a read timeout and its default
  retry policy can try several times inside one call and spend the whole budget.
  Give each client a connect and a read timeout and a single attempt, let the
  function's own budgeted retry loop decide, and check attempts x timeout against
  the function's limit.
- **Line up the clocks.** Read duration, error and throttle counts per minute
  around the spike; platform logs are in UTC, so convert before comparing with
  what the user saw.
- **Check which file really loads.** Shared code may come from a layer or a
  dependency bundle, not the function's own package: confirm the import path
  before you patch.
- **Read a failed message without consuming it.** A dead-letter message can be
  read with a zero visibility timeout (it stays queued, though its receive count
  rises); match its time to the log window.
- **Red test first:** a fake client that never answers must make the call give up
  inside the budget.

Live logs, metrics and queues need account access this team may not have: ask for
an export, or hand that read to whoever owns the account.
