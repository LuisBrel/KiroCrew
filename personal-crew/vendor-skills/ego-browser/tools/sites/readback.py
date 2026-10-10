"""Read-back after a T1 or T2 site action: did the change land, and only that change?

The site packs end each T1/T2 action with a fresh snapshot (or an export) saved to a
file in the task's working folder. This checks it, offline.

Usage:
  python3 tools/sites/readback.py OBSERVED --expect TEXT [--expect TEXT ...] [--absent TEXT ...]
  python3 tools/sites/readback.py OBSERVED --exact APPROVED_FILE

--expect / --absent match after whitespace is collapsed (case-sensitive), so a snapshot's
line breaks and indentation do not matter. --exact compares the whole observed text with
the approved text, allowing only: CRLF -> LF, trailing spaces on a line, one trailing
newline. Invisible characters (no-break and zero-width spaces, BOM, bidi marks) in the
observed text are reported in both modes.

Exit codes: 0 MATCH, 1 MISMATCH, 2 bad arguments or unreadable file.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

INVISIBLE = {0x00A0: "NO-BREAK SPACE", 0x200B: "ZERO WIDTH SPACE", 0x200C: "ZERO WIDTH NON-JOINER",
             0x200D: "ZERO WIDTH JOINER", 0x200E: "LEFT-TO-RIGHT MARK", 0x200F: "RIGHT-TO-LEFT MARK",
             0x2028: "LINE SEPARATOR", 0x2029: "PARAGRAPH SEPARATOR", 0xFEFF: "BYTE ORDER MARK"}


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text.replace("\r\n", "\n"))).strip()


def allowlisted(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    out = "\n".join(line.rstrip(" \t") for line in lines)
    return out[:-1] if out.endswith("\n") else out


def invisible_chars(text: str) -> list[str]:
    return [f"U+{ord(ch):04X} {INVISIBLE[ord(ch)]} at {i}" for i, ch in enumerate(text) if ord(ch) in INVISIBLE]


@dataclass
class Result:
    ok: bool
    missing: list[str] = field(default_factory=list)
    unexpected: list[str] = field(default_factory=list)
    diff: list[str] = field(default_factory=list)
    invisible: list[str] = field(default_factory=list)

    def report(self) -> str:
        lines = ["MATCH" if self.ok else "MISMATCH"]
        lines += [f"missing: {m}" for m in self.missing]
        lines += [f"still present: {u}" for u in self.unexpected]
        lines += self.diff
        lines += [f"suspect {c}" for c in self.invisible]
        return "\n".join(lines)


def verify(observed: str, expect=(), absent=()) -> Result:
    """Every expect string is present and every absent string is gone."""
    if not expect and not absent:
        raise ValueError("give at least one expected or absent text: a read-back that checks nothing proves nothing")
    seen = collapse(observed)
    missing = [e for e in expect if collapse(e) not in seen]
    unexpected = [a for a in absent if collapse(a) in seen]
    return Result(not missing and not unexpected, missing, unexpected, invisible=invisible_chars(observed))


def verify_exact(observed: str, approved: str) -> Result:
    a, b = allowlisted(approved), allowlisted(observed)
    diff = [] if a == b else list(difflib.unified_diff(a.split("\n"), b.split("\n"), "approved", "observed",
                                                         lineterm=""))
    return Result(a == b, diff=diff, invisible=invisible_chars(observed))


def verify_page(page, expect=(), absent=(), scope: str = "full_page") -> Result:
    """Same check against an object with snapshot(scope=...) returning text (a test double, or a bridge)."""
    return verify(str(page.snapshot(scope=scope)), expect, absent)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Read-back check for a site action.")
    parser.add_argument("observed", help="file holding the snapshot or exported text taken after the action")
    parser.add_argument("--expect", action="append", default=[], help="text that must now be on the page")
    parser.add_argument("--absent", action="append", default=[], help="text that must now be gone")
    parser.add_argument("--exact", help="approved text file; compare the whole observed text with it")
    args = parser.parse_args(argv)
    try:
        observed = Path(args.observed).read_text(encoding="utf-8")
        if args.exact:
            if args.expect or args.absent:
                print("readback: use --exact alone")
                return 2
            result = verify_exact(observed, Path(args.exact).read_text(encoding="utf-8"))
        else:
            result = verify(observed, args.expect, args.absent)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"readback: {exc}")
        return 2
    print(result.report())
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
