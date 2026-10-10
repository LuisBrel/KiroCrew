"""Pipeline Studio's test session writes no bytecode, here or in the bundled engine.

Several UI tests import the bundled engine's ``pipeline`` package in-process (they put
``engine/`` on sys.path), and the backend and engine helpers run as child Pythons. Left
on, Python caches each imported engine module as ``engine/**/__pycache__/*.pyc``: files
the engine does not ship, which tests/test_bundled_engine.py then counts against the
bundle's head tree. Turning bytecode off here, before any test module is imported, keeps
``engine/`` exactly as shipped; the environment variable carries the same setting into
every child Python the tests start.
"""
from __future__ import annotations

import os
import sys

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
