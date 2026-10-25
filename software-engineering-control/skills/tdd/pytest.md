# pytest: the rules that keep tests honest

For a project that tests with pytest. Where the repository already has its own
fixture or helper for one of these, use that. Checked against pytest 9.0.2.

## Fixtures

- Put a fixture in the nearest `conftest.py` that every user of it can see. A
  fixture one file uses stays in that file.
- Give a fixture the narrowest scope that is still fast. A `module` or `session`
  fixture is shared state: no test may change it. It cannot use a
  function-scoped fixture (`tmp_path`, `monkeypatch`); use `tmp_path_factory`, or
  set the value before the shared object is built.
- Clean up after `yield` inside the fixture, not in the test: that code runs even
  when the test fails.
- Use `autouse=True` only for a guard every test needs (no network, an isolated
  data folder). Each one runs for every test.

## Isolation

- `monkeypatch.setattr`, `setenv`, `delenv`, `setitem`, `delitem`, `chdir` and
  `syspath_prepend` are undone at teardown. A raw edit to `os.environ` or
  `sys.modules` is not, and leaks into later tests.
- Patch the name where the code under test looks it up
  (`app.service.client`), not where it was defined.
- Files go under `tmp_path`, never a fixed path in the home folder or the
  repository.
- Assert on output with `capsys` and on logs with `caplog`; call
  `caplog.set_level(...)` first, or records below the logger's level are not
  captured.
- Hand time and randomness in through a parameter or a fixture. Do not sleep to
  wait for a clock, and do not seed a global generator.

## Parametrize

- `@pytest.mark.parametrize(..., ids=...)`, so a failing case names itself.
- A single known-bad case is
  `pytest.param(..., marks=pytest.mark.xfail(strict=True, reason="..."))`: strict,
  so the fix has to remove the marker.
- Parametrize the inputs of one behaviour. Different assertions are different
  tests.

## Errors and warnings

- `with pytest.raises(ValueError, match="..."):` around the one call that should
  raise. `match` is a regular-expression search, so escape literal brackets.
- `pytest.warns` works the same way. Turn warnings from your own code into errors
  with the `filterwarnings` setting, so a new one fails the run.

## Markers and selection

- Register every custom marker in the config and run with `--strict-markers`: a
  misspelt marker then fails instead of quietly selecting nothing.
- Keep slow, network and integration tests behind a marker that is off by
  default, and run them on purpose.
- Read the exit code: 0 passed, 1 tests failed, 2 interrupted, 3 internal error,
  4 usage error, 5 no tests collected. Exit 5 is never a pass.

## Running

- `-rfE` lists failing and erroring ids in the summary; `--tb=short` keeps logs
  small.
- `--collect-only -q` lists the ids a run would execute. Compare id lists, not
  counts.
- When nothing may be written into the tree: `python -B`, `-p no:cacheprovider`
  and `--basetemp` outside the repository.
- When order matters to a diagnosis and pytest-randomly is installed, pass
  `-p no:randomly` on every run you compare.
