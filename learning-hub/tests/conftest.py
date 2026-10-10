"""Per-test isolation for import state that would otherwise outlive a test.

``service.load_hub`` puts the configured protocol's ``scripts/`` on ``sys.path`` and
leaves the adapter and its sibling modules in ``sys.modules``; on Windows several
tests also stub ``fcntl``. A test that loaded a synthetic protocol used to leave its
``scripts/`` ahead of the real one, so a later real load imported the synthetic
``state_store`` (R14-Y: 3 errors in the full run, 0 when each file ran alone).
"""
from __future__ import annotations

import sys

import pytest

PROTOCOL_MODULES = ("state_store", "tutor_handoff", "family_courses", "learning_hub_protocol_adapter", "fcntl",
                    "portable_fs")


@pytest.fixture(autouse=True)
def _isolate_import_state():
    path = list(sys.path)
    saved = {name: sys.modules.get(name) for name in PROTOCOL_MODULES}
    yield
    sys.path[:] = path
    for name, module in saved.items():
        if module is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = module
