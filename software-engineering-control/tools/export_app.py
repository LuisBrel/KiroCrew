"""Export this app without its host-only ``internal/`` folder, and check for host details.

    python tools/export_app.py OUT_DIR       copy the app minus internal/, then scan the copy
    python tools/export_app.py --zip FILE    the same, packed as FILE (top folder = the app's name)
    python tools/export_app.py --check       scan the shippable tree in place; write nothing
    python tools/export_app.py --scan FILE   scan one or more files, e.g. a draft lesson

A host keeps its own words in ``internal/leak-terms.txt``: one Python regex per line,
case-sensitive, ``#`` starts a comment. That file never ships, so an exported copy is
checked with the generic home-path patterns below plus whatever its new host adds.
Exit codes: 0 clean, 1 a host detail was found, 2 bad use.
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
CACHE_DIRS = {"__pycache__", ".pytest_cache", ".git", "node_modules", ".venv"}
SKIP_SUFFIXES = {".pyc", ".pyo"}
# A personal home directory ties a file to one machine.
GENERIC = (
    r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+",
    r"/Users/[A-Za-z0-9._-]+/",
    r"/home/[A-Za-z0-9._-]+/",
)


def load_patterns(app: Path = APP) -> list[re.Pattern[str]]:
    """The generic patterns plus the host's own words, when the host has any."""
    terms = list(GENERIC)
    extra = app / "internal" / "leak-terms.txt"
    if extra.is_file():
        for line in extra.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                terms.append(line)
    return [re.compile(term) for term in terms]


def scan_text(text: str, patterns) -> list[str]:
    return [pattern.pattern for pattern in patterns if pattern.search(text)]


def shippable_files(root: Path):
    """Every file under *root* except the top-level internal/ folder and caches."""
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        dirnames[:] = sorted(d for d in dirnames
                             if d not in CACHE_DIRS and not (here == root and d == "internal"))
        for name in sorted(filenames):
            if Path(name).suffix not in SKIP_SUFFIXES:
                yield here / name


def scan_tree(root: Path, patterns) -> list[tuple[str, int, str]]:
    found = []
    for path in shippable_files(root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pattern in patterns:
            match = pattern.search(text)
            if match:
                line = text.count("\n", 0, match.start()) + 1
                found.append((path.relative_to(root).as_posix(), line, pattern.pattern))
    return found


def _report(found, ok_message: str) -> int:
    for rel, line, pattern in found:
        print(f"HOST DETAIL {rel}:{line} matches {pattern}")
    if found:
        print(f"NOT CLEAN: {len(found)} host detail(s); do not share this copy")
        return 1
    print(f"clean: {ok_message}")
    return 0


def export(out: Path, app: Path = APP) -> int:
    out = Path(out)
    if out.resolve().is_relative_to(app.resolve()):
        print(f"refused: {out} is inside the app", file=sys.stderr)
        return 2
    if out.exists() and any(out.iterdir()):
        print(f"refused: {out} exists and is not empty", file=sys.stderr)
        return 2
    patterns = load_patterns(app)  # host words come from the source, not the copy
    for path in shippable_files(app):
        target = out / path.relative_to(app)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    return _report(scan_tree(out, patterns), f"exported to {out}")


def export_zip(out: Path, app: Path = APP) -> int:
    """Export into a temporary folder, scan it, and pack it only when it is clean."""
    out = Path(out).resolve()
    if out.suffix.lower() != ".zip":
        print(f"refused: {out} does not end in .zip", file=sys.stderr)
        return 2
    if out.is_relative_to(app.resolve()):
        print(f"refused: {out} is inside the app", file=sys.stderr)
        return 2
    if out.exists():
        print(f"refused: {out} already exists", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / app.name
        code = export(staged, app)
        if code != 0:
            return code
        out.parent.mkdir(parents=True, exist_ok=True)
        files = sorted(p for p in staged.rglob("*") if p.is_file())
        with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in files:
                zf.write(path, (Path(app.name) / path.relative_to(staged)).as_posix())
    print(f"zip: {out} ({len(files)} files)")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        return _report(scan_tree(APP, load_patterns()), "the shippable tree names no host detail")
    if len(argv) > 1 and argv[0] == "--scan":
        patterns = load_patterns()
        found = [(name, 0, hit) for name in argv[1:]
                 for hit in scan_text(Path(name).read_text(encoding="utf-8"), patterns)]
        return _report(found, "no host detail")
    if len(argv) == 2 and argv[0] == "--zip":
        return export_zip(Path(argv[1]))
    if len(argv) == 1 and not argv[0].startswith("-"):
        return export(Path(argv[0]))
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
