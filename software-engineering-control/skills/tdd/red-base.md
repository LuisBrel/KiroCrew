# No new failures on a base that is already red

Read this when the suite already fails before your change and you must show your change adds no failure.

## Rules

- When the base is red, do not say "all green" or compare counts. Compare failing test NAMES: base failures,
  head failures, and the difference. The claim is `NEW=0`, with the list of names that were already red.
- When you take the baseline, do not run it in your own working tree. Run it in a clean detached worktree at the
  base commit (`git worktree add --detach <dir> <base>`), with the same interpreter, flags and environment as the
  head run.
- When a run hangs or a watchdog kills it, do not lose the whole run: run one process per test file, each with a
  hard timeout and its own log, and record a timed-out file as TIMEOUT, not as passed.
- When a name fails on head but not on base, do not call it new straight away. Rerun that test alone on both
  trees a few times; a test that fails on both, or now and then on either, is a flake or an order effect: report
  it as such.
- When a test is new, do not count it as proof until you have seen it fail on the base (or on a copy with the fix
  undone), through its own assertion.
- When a log has no summary line, do not count it as a pass: it was not run.
- When the runner caches results or writes bytecode, do not leave that on: run with `-B` (or
  `PYTHONDONTWRITEBYTECODE=1`) and without the cache plugin, so a cached file cannot hide a change.

## Report

`base <sha>: N failed; head <sha>: M failed; NEW=0 (names ...); GONE: names that now pass, each explained`.
