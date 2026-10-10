#!/usr/bin/env python3
"""Skill-estate hygiene: find duplicated skills and clear regenerated leftovers.

Two jobs, both read-only unless you pass --apply.

`report` (default)
    Walks every skill root on this machine, groups entries by skill name, and
    prints the names that exist in more than one *distinct* location -- with a
    verdict of "same content" (harmless copies) or "diverged" (needs a decision).
    It also lists `.X.superseded` / `.X.user-backup` leftovers.

`clean-leftovers --apply`
    Moves those leftovers into a timestamped backup directory. They are not
    authored content: KiroCrew's builtin-app updates rename the old copy aside
    instead of deleting it, so they reappear after every app update and are
    cleared the same way each time. Without --apply it only lists them.

Exit codes: 0 clean, 1 something needs attention (diverged duplicates or leftovers).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import shutil
import sys

# Host skill roots. Installed app skills are reached through the links KiroCrew
# keeps in ~/.kiro/crew/skills, so no app needs a root of its own here.
ROOTS = {
    "crew": "~/.kiro/crew/skills",
    "kiro": "~/.kiro/skills",
    "claude": "~/.claude/skills",
    "codex": "~/.codex/skills",
}

# A root may hold third-party packages under this transparent container (the
# old agents layout); they are compared by bare skill name across every root.
EXTERNAL_DIR = "external-skills"


def root_path(value: str) -> str:
    return os.path.expanduser(value)


def digest(path: str) -> str:
    try:
        with open(path, "rb") as handle:
            return hashlib.sha256(handle.read()).hexdigest()[:12]
    except OSError:
        return "unreadable"


def iter_skills(root: str):
    """Yield (name, real_path, is_link) for skills, incl. app namespaces.

    `external-skills/` is a transparent container: its children are reported by
    their bare name so they compare against the same name in another root.
    """
    if not os.path.isdir(root):
        return
    for entry in sorted(os.listdir(root)):
        path = os.path.join(root, entry)
        if entry.startswith("."):
            continue
        if os.path.isfile(os.path.join(path, "SKILL.md")):
            yield entry, os.path.realpath(path), os.path.islink(path)
        elif os.path.isdir(path):
            for child in sorted(os.listdir(path)):
                child_path = os.path.join(path, child)
                if os.path.isfile(os.path.join(child_path, "SKILL.md")):
                    label = child if entry == EXTERNAL_DIR else f"{entry}/{child}"
                    yield label, os.path.realpath(child_path), os.path.islink(child_path)


def leftovers(root: str) -> list[str]:
    found: list[str] = []
    for base, dirs, _files in os.walk(root):
        for name in list(dirs):
            if name.startswith(".") and (name.endswith(".superseded") or ".user-backup" in name):
                found.append(os.path.join(base, name))
                dirs.remove(name)  # it moves as a whole; never list what is inside it
    return found


def report() -> int:
    locations: dict[str, list[tuple[str, str, bool]]] = {}
    for label, raw in ROOTS.items():
        for name, real, is_link in iter_skills(root_path(raw)):
            locations.setdefault(name, []).append((label, real, is_link))

    multi = {n: v for n, v in locations.items() if len({real for _, real, _ in v}) > 1}
    attention = 0

    print(f"roots scanned: {len(ROOTS)}   distinct skill names: {len(locations)}")
    print(f"names in more than one distinct location: {len(multi)}")
    for name, entries in sorted(multi.items()):
        hashes = {digest(os.path.join(real, "SKILL.md")) for _, real, _ in entries}
        verdict = "same content" if len(hashes) == 1 else "DIVERGED"
        if verdict == "DIVERGED":
            attention += 1
        print(f"  {name:26} {verdict}")
        for label, real, _is_link in entries:
            print(f"      {label:15} {digest(os.path.join(real, 'SKILL.md'))}  {real.replace(os.path.expanduser('~'), '~')}")

    print()
    total = 0
    for label, raw in ROOTS.items():
        found = leftovers(root_path(raw))
        if found:
            total += len(found)
            attention += 1
            print(f"leftovers in {label}: {len(found)}")
            for path in found:
                print(f"  {path.replace(os.path.expanduser('~'), '~')}")
    if not total:
        print("leftovers: none")
    return 1 if attention else 0


def clean_leftovers(apply: bool) -> int:
    # Every root `report` counts, so a clean run leaves `report` with nothing to flag.
    found = [(label, root_path(raw), path) for label, raw in ROOTS.items()
             for path in leftovers(root_path(raw))]
    if not found:
        print("no leftovers to clear")
        return 0
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    target_root = os.path.expanduser(f"~/.kiro/crew/backups/skill-leftovers-{stamp}")
    print(f"{len(found)} leftovers found; backup target {target_root}")
    for label, root, path in found:
        rel = os.path.relpath(path, root)
        print(f"  {'moving' if apply else 'would move'}  {label}/{rel}")
    if not apply:
        print("dry run -- pass --apply to move them")
        return 1
    for label, root, path in found:
        rel = os.path.relpath(path, root)
        destination = os.path.join(target_root, label, rel)
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        shutil.move(path, destination)
    print(f"moved {len(found)} leftovers to {target_root}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", default="report", choices=("report", "clean-leftovers"))
    parser.add_argument("--apply", action="store_true", help="perform the change instead of printing it")
    args = parser.parse_args()
    if args.command == "clean-leftovers":
        return clean_leftovers(args.apply)
    return report()


if __name__ == "__main__":
    sys.exit(main())
