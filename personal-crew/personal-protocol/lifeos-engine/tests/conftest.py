from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from runtime.app import build_runtime


@pytest.fixture
def runtime(tmp_path):
    context = build_runtime(ROOT, tmp_path / "lifeos.db")
    try:
        yield context
    finally:
        context.close()


@pytest.fixture
def root():
    return ROOT
