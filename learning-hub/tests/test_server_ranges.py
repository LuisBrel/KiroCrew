"""server.range_slice: one ranged request, answered exactly, or refused honestly."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
import server  # noqa: E402

TOTAL = 1000


@pytest.mark.parametrize("spec,expected", [
    (None, (0, 999, False)),                    # no header: the whole file, as before
    ("", (0, 999, False)),
    ("items=0-10", (0, 999, False)),            # not a bytes unit
    ("bytes=abc", (0, 999, False)),             # unparseable: ignored, not an error
    ("bytes=0-1023", (0, 999, True)),           # a browser's opening request, clamped
    ("bytes=1000-2000", (1000, 999, True)),     # clamped to the end of the file
    ("bytes=1000-", (1000, 999, True)),         # open-ended
    ("bytes=-200", (800, 999, True)),           # suffix
    ("bytes=-5000", (0, 999, True)),            # a suffix longer than the file
    ("bytes=0-9,20-29", (0, 999, False)),       # multi-range is ignored, not faked
])
def test_range_slice(spec, expected):
    assert server.range_slice(spec, TOTAL) == expected


def test_unsatisfiable_range_is_left_for_the_caller_to_refuse():
    # start > end is how reply() recognises 416, so the parser must not hide it.
    start, end, partial = server.range_slice("bytes=999999-", TOTAL)
    assert partial is True and start > end


def test_empty_output_yields_no_body():
    assert server.range_slice("bytes=0-10", 0) == (0, -1, False)
