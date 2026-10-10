"""The bundled Learning Protocol's host-capability skips, re-exported for these tests.

One rule for both suites: skip only when THIS host lacks the capability (WinError
1314 for a symlink, no os.mkfifo, no POSIX permission bits) and re-raise anything
else. The implementation is ``learning-protocol/tests/host_caps.py``.

``kiro_crew_missing`` is Learning's own: the tests that drive the real KiroCrew host
package skip only when that package is absent (run them with ``run_host_tests.py``).
"""
from __future__ import annotations

import importlib
import importlib.util
import unittest
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "learning-protocol" / "tests" / "host_caps.py"
_spec = importlib.util.spec_from_file_location("learning_protocol_host_caps", _PATH)
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

symlink_to = _module.symlink_to
symlink_or_reason = _module.symlink_or_reason
directory_junction = _module.directory_junction
mkfifo = _module.mkfifo
chmod_posix = _module.chmod_posix
require_posix_modes = _module.require_posix_modes

KIRO_CREW_MISSING_REASON = "KiroCrew host package not importable"


def kiro_crew_missing():
    """True only when the KiroCrew host package itself cannot be found by this interpreter.

    When kiro_crew IS present, any error its own import raises (a missing dependency, a
    broken submodule) propagates, so a broken host fails the run instead of skipping it.
    """
    try:
        importlib.import_module("kiro_crew")
    except ModuleNotFoundError as exc:
        if exc.name == "kiro_crew":
            return True
        raise
    return False


def requires_kiro_crew():
    """Skip decorator for a test that needs kiro_crew; evaluated when called."""
    return unittest.skipIf(kiro_crew_missing(), KIRO_CREW_MISSING_REASON)
