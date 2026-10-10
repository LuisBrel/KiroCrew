"""Run Learning's KiroCrew-host tests in KiroCrew's own bundled Python, read-only.

``tests/test_gateway_routes.py`` and ``tests/test_publication.py`` drive the real
KiroCrew host package (``kiro_crew``: its route registry, member-memory binding and
knowledge store). Under any interpreter that lacks that package, the tests that need
it are SKIPPED with the reason "KiroCrew host package not importable" (see
``host_caps.kiro_crew_missing``). This script runs exactly those two files where the
package IS importable, so they pass or fail for real.

    python tests/run_host_tests.py
    python tests/run_host_tests.py --python <path to KiroCrew's python> --pytest-site <dir>

Interpreter, first match wins: ``--python``, the ``LEARNING_HUB_HOST_PYTHON``
environment variable, then KiroCrew's bundled backend on Windows,
``%LOCALAPPDATA%\\KiroCrewInternal\\current\\resources\\backend-dist\\kirocrew-backend\\python.exe``.
On macOS and Linux pass ``--python`` or set the variable.

That bundled Python has no pytest. ``--pytest-site`` (or ``LEARNING_HUB_PYTEST_SITE``)
names a directory holding pytest and its dependencies for the same Python version; it
is put on ``PYTHONPATH`` for this run only. Without one, the files run under the
standard library's ``unittest``, which they also support.

Read-only towards KiroCrew: ``-B`` and ``PYTHONDONTWRITEBYTECODE=1`` (no ``.pyc`` into
the install), pytest's cache plugin off, and ``KIROCREW_HOME``, ``KIROCREW_SCRATCH``,
``TMP``/``TEMP`` and pytest's basetemp all inside one fresh temporary directory that is
deleted afterwards (``--keep-temp`` keeps it). ``KIROCREW_PROFILE=standalone`` and
``KIROCREW_POD=1`` keep the host package off the live gateway's configuration;
``AWS_*``, ``PYTHONPATH`` and ``PYTHONHOME`` are not passed through. The script refuses
to run when ``kiro_crew`` cannot be imported, so a run can never pass by skipping.

Exit code: the test run's own, 2 for a setup refusal, 124 on ``--timeout``.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LH = Path(__file__).resolve().parents[1]
HOST_TEST_FILES = ("test_gateway_routes.py", "test_publication.py")
BUNDLED = ("KiroCrewInternal", "current", "resources", "backend-dist", "kirocrew-backend", "python.exe")


def host_python(explicit: str | None) -> Path | None:
    chosen = explicit or os.environ.get("LEARNING_HUB_HOST_PYTHON")
    if chosen:
        return Path(chosen)
    local = os.environ.get("LOCALAPPDATA")
    return Path(local, *BUNDLED) if local else None


def child_env(temp: Path, pytest_site: str | None) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("AWS_") and k.upper() not in ("PYTHONPATH", "PYTHONHOME")}
    for sub in ("kc-home", "scratch", "temp"):
        (temp / sub).mkdir()
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", KIROCREW_PROFILE="standalone",
               KIROCREW_POD="1", KIROCREW_HOME=str(temp / "kc-home"), KIROCREW_SCRATCH=str(temp / "scratch"),
               TMP=str(temp / "temp"), TEMP=str(temp / "temp"), TMPDIR=str(temp / "temp"))
    if pytest_site:
        env["PYTHONPATH"] = pytest_site
    return env


def imports(python: Path, module: str, env: dict[str, str]) -> bool:
    probe = subprocess.run([str(python), "-B", "-c", f"import {module}"], env=env, cwd=str(LH),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    return probe.returncode == 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--python", help="interpreter that can import kiro_crew (default: KiroCrew's bundled one)")
    parser.add_argument("--pytest-site", default=os.environ.get("LEARNING_HUB_PYTEST_SITE"),
                        help="directory holding pytest for that interpreter; without it, unittest runs the files")
    parser.add_argument("--timeout", type=int, default=900, help="hard cap in seconds (default 900)")
    parser.add_argument("--keep-temp", action="store_true", help="keep the temporary directory for inspection")
    args = parser.parse_args(argv)

    python = host_python(args.python)
    if python is None or not python.is_file():
        print(f"run_host_tests: no host interpreter at {python}; pass --python or set LEARNING_HUB_HOST_PYTHON",
              file=sys.stderr)
        return 2
    temp = Path(tempfile.mkdtemp(prefix="learning-hub-host-tests-"))
    try:
        env = child_env(temp, args.pytest_site)
        if not imports(python, "kiro_crew", env):
            print(f"run_host_tests: {python} cannot import kiro_crew; refusing a run that would only skip",
                  file=sys.stderr)
            return 2
        if imports(python, "pytest", env):
            cmd = [str(python), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfEs",
                   *(f"tests/{name}" for name in HOST_TEST_FILES), f"--basetemp={temp / 'basetemp'}"]
            cwd = LH
        else:
            cmd = [str(python), "-B", "-m", "unittest", "-v", *(Path(name).stem for name in HOST_TEST_FILES)]
            cwd = LH / "tests"
        print(f"run_host_tests: {' '.join(cmd)}  (cwd {cwd})", flush=True)
        try:
            return subprocess.run(cmd, cwd=str(cwd), env=env, timeout=args.timeout).returncode
        except subprocess.TimeoutExpired:
            print(f"run_host_tests: TIMEOUT after {args.timeout}s", file=sys.stderr)
            return 124
    finally:
        if args.keep_temp:
            print(f"run_host_tests: temporary directory kept at {temp}")
        else:
            shutil.rmtree(temp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
