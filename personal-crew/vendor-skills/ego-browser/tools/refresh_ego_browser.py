"""Import a new Ego Lite vendor version into this skill without touching the local router.

Usage:
  python3 tools/refresh_ego_browser.py --from PATH            # dry run: show the diff, write nothing
  python3 tools/refresh_ego_browser.py --from PATH --apply    # replace the vendor files

PATH is the upgraded vendor skill folder (holding its SKILL.md), or that SKILL.md
alone. Only these files are ever written, all vendor-owned:

  references/vendor-SKILL.md  <- the vendor's SKILL.md, verbatim
  references/api.md, references/install.md, references/clearing-state.md,
  scripts/install.sh, learnings/**                       (folder source only)

Never written, whatever the source ships: SKILL.md (the Personal Crew router),
UPSTREAM.md, references/autopost.md, tools/, references/linkedin/ (the LinkedIn desk), references/sites/ (the
site packs), a leftover state/,
and the LinkedIn records (user data in the app's data/linkedin/, or wherever
LINKEDIN_DESK_STATE points). A planned write to any of them is refused before anything is
written, and the tool hashes them before and after and fails if any changed. A
file upstream no longer ships is reported, not deleted. Everything is local: no
network.

Exit codes: 0 done (or nothing to change); 1 a protected file would change or
changed (bug); 2 bad source (missing, not ego-browser, a router, or inside this
folder).
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent / "linkedin"))
import desk_paths  # noqa: E402  (the LinkedIn records: user data, never written here)
ROUTER_MARKER = "personal-crew-local-router"
VENDOR_COPY = "references/vendor-SKILL.md"
VENDOR_FILES = ("references/api.md", "references/install.md", "references/clearing-state.md",
                "scripts/install.sh")
VENDOR_TREE = "learnings"
PROTECTED = ("SKILL.md", "UPSTREAM.md", "references/autopost.md")
PROTECTED_TREES = ("tools", "references/linkedin", "references/sites", "state")
EXECUTABLE = {"scripts/install.sh"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def protected_digest(skill_dir: Path) -> dict[str, str]:
    out = {p: sha((skill_dir / p).read_bytes()) for p in PROTECTED if (skill_dir / p).is_file()}
    for tree in PROTECTED_TREES:
        for path in sorted((skill_dir / tree).rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                out[path.relative_to(skill_dir).as_posix()] = sha(path.read_bytes())
    return out


def records_root(skill_dir: Path):
    """The LinkedIn records folder for this skill, or None when it cannot be resolved."""
    try:
        return desk_paths.state_root(skill_root=skill_dir).resolve()
    except desk_paths.StateRootError:
        return None


def records_digest(root) -> dict[str, str]:
    if root is None or not root.is_dir():
        return {}
    return {"records:" + p.relative_to(root).as_posix(): sha(p.read_bytes())
            for p in sorted(root.rglob("*")) if p.is_file()}


def inside(path: Path, root) -> bool:
    if root is None:
        return False
    try:
        path.resolve().relative_to(root)
        return True
    except ValueError:
        return False


def is_protected(rel: str) -> bool:
    """True for a path this tool must never write (the router and every local tree)."""
    return rel in PROTECTED or any(rel == t or rel.startswith(t + "/") for t in PROTECTED_TREES)


def front_matter_value(text: str, key: str) -> str:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not match:
        return ""
    found = re.search(rf"(?m)^\s*{re.escape(key)}:\s*(.+?)\s*$", match.group(1))
    return found.group(1).strip().strip("'\"") if found else ""


def plan(source: Path, skill_dir: Path) -> list[tuple[str, bytes]]:
    """(relative destination, new bytes) for every vendor file the source provides."""
    source_dir = source if source.is_dir() else source.parent
    skill_md = source / "SKILL.md" if source.is_dir() else source
    items = [(VENDOR_COPY, skill_md.read_bytes())]
    if source.is_dir():
        for rel in VENDOR_FILES:
            if (source_dir / rel).is_file():
                items.append((rel, (source_dir / rel).read_bytes()))
        tree = source_dir / VENDOR_TREE
        if tree.is_dir():
            for path in sorted(tree.rglob("*")):
                if path.is_file():
                    items.append((path.relative_to(source_dir).as_posix(), path.read_bytes()))
    return items


def check_source(source: Path, skill_dir: Path) -> str:
    skill_md = source / "SKILL.md" if source.is_dir() else source
    if not skill_md.is_file():
        return f"no SKILL.md at {skill_md}"
    try:
        skill_md.resolve().relative_to(skill_dir.resolve())
        return "the source is inside this skill folder; point --from at the upgraded vendor copy"
    except ValueError:
        pass
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    if ROUTER_MARKER in text:
        return "the source is a Personal Crew router, not a vendor SKILL.md"
    if front_matter_value(text, "name") != "ego-browser":
        return "the source SKILL.md does not declare name: ego-browser"
    return ""


def write_atomic(path: Path, data: bytes, executable: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".refresh-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        if executable:
            os.chmod(tmp, 0o755)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main(argv: list[str] | None = None, skill_dir: Path = SKILL_DIR) -> int:
    parser = argparse.ArgumentParser(description="Import a new Ego Lite vendor version.")
    parser.add_argument("--from", dest="source", required=True, help="upgraded vendor folder or its SKILL.md")
    parser.add_argument("--apply", action="store_true", help="write the vendor files (default: dry run)")
    args = parser.parse_args(argv)
    source = Path(args.source).expanduser()

    problem = check_source(source, skill_dir)
    if problem:
        print(f"refresh: refused: {problem}")
        return 2

    records = records_root(skill_dir)
    before = {**protected_digest(skill_dir), **records_digest(records)}
    items = plan(source, skill_dir)
    blocked = sorted(rel for rel, _ in items if is_protected(rel) or inside(skill_dir / rel, records))
    if blocked:
        print("refresh: ERROR refused to write protected paths: " + ", ".join(blocked))
        return 1
    changes = []
    for rel, data in items:
        current = skill_dir / rel
        old = current.read_bytes() if current.is_file() else None
        if old != data:
            changes.append((rel, old, data))

    old_vendor = (skill_dir / VENDOR_COPY).read_text(encoding="utf-8", errors="replace")
    new_bytes = items[0][1]
    new_vendor = new_bytes.decode("utf-8", errors="replace")
    sys.stdout.writelines(difflib.unified_diff(
        old_vendor.splitlines(keepends=True), new_vendor.splitlines(keepends=True),
        fromfile="a/" + VENDOR_COPY, tofile="b/" + VENDOR_COPY))
    for rel, old, data in changes:
        state = "new" if old is None else "changed"
        print(f"{state}: {rel} ({len(data)} bytes)")
    if source.is_dir() and (skill_dir / VENDOR_TREE).is_dir():
        shipped = {rel for rel, _ in items}
        for path in sorted((skill_dir / VENDOR_TREE).rglob("*")):
            rel = path.relative_to(skill_dir).as_posix()
            if path.is_file() and rel not in shipped:
                print(f"no longer shipped (left in place, remove by hand if intended): {rel}")
    print(f"version: {front_matter_value(old_vendor, 'version') or '?'} -> "
          f"{front_matter_value(new_vendor, 'version') or '?'}; "
          f"vendor SKILL.md sha256 {sha(new_bytes)}")

    if not changes:
        print("refresh: nothing to change")
        return 0
    if not args.apply:
        print(f"refresh: DRY RUN, {len(changes)} vendor file(s) would change; re-run with --apply")
        return 0
    for rel, _old, data in changes:
        write_atomic(skill_dir / rel, data, rel in EXECUTABLE)
    if {**protected_digest(skill_dir), **records_digest(records)} != before:
        print("refresh: ERROR a protected file changed (SKILL.md, UPSTREAM.md, references/autopost.md, tools/, "
              "references/linkedin/, references/sites/ or state/)")
        return 1
    print(f"refresh: applied {len(changes)} vendor file(s); the router was not touched. "
          "Update the version and sha256 rows in UPSTREAM.md, then run tests/test_ego_browser.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
