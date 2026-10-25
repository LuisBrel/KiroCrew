#!/usr/bin/env python3
"""Read-only drift gate for the two agent-system skill kits.

The vendor-neutral kit in this package is DERIVED from the Apple kit: the Apple
kit is the superset, and this one drops Apple-only skills and rewrites the
Apple-specific leader/persona references. Byte differences are therefore
expected — but an UNRECORDED difference is drift, and that is what silently
happens when one side is edited and the other is forgotten.

Enforced:
  1. every skill in both kits is byte-identical, or recorded in
     `library/agent-system/divergence-from-apple-kit.json` with the reviewed digests;
  2. every Apple-only skill is recorded (this kit must not lose a counterpart
     silently, and must not gain an Apple skill by accident);
  3. this kit carries no skill the Apple kit lacks (it is a subset);
  4. the Apple app's generated `library/agent-system/skills` capture equals its kit
     (this app's library IS its kit since the 2026-10-02 unification, so it has no
     separate capture to compare).

  python3 tools/check_agent_system_drift.py            # check, from the app folder
  python3 tools/check_agent_system_drift.py --update   # re-record after review
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APPLE_KIT = ROOT / "_sources/apple-protocol-dormant/kit/agent-system/skills"
SWE_KIT = ROOT / "software-engineering-control/library/agent-system/skills"
APPLE_LIB = ROOT / "apple-engineering-control/library/agent-system/skills"
MANIFEST = ROOT / "software-engineering-control/library/agent-system/divergence-from-apple-kit.json"


def digest(path: Path) -> str | None:
    if not path.is_file():
        return None
    # Normalise CRLF so a Windows autocrlf checkout hashes like the LF source.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def skill_digests(root: Path) -> dict[str, str]:
    if not root.is_dir():
        return {}
    return {d.name: digest(d / "SKILL.md")
            for d in sorted(root.iterdir())
            if (d / "SKILL.md").is_file()}


def build_manifest(apple: dict[str, str], swe: dict[str, str]) -> dict:
    diverged = {name: {"apple": apple[name], "swe": swe[name]}
                for name in sorted(set(apple) & set(swe))
                if apple[name] != swe[name]}
    return {
        "schema": "kirocrew.agent-system.divergence.v1",
        "derived_from": APPLE_KIT.relative_to(ROOT).as_posix(),
        "note": (
            "Reviewed divergence between the Apple kit and the vendor-neutral kit. "
            f"The {len(diverged)} sorted names below differ by reviewed edits (de-Applefication of "
            "leader/persona and skill names, and source-pointer differences between the two "
            "libraries). A digest change here means one side was edited: re-review, then rerun "
            "with --update."
        ),
        "diverged": diverged,
        "apple_only": sorted(set(apple) - set(swe)),
    }


def check(*, update: bool) -> list[str]:
    apple, swe = skill_digests(APPLE_KIT), skill_digests(SWE_KIT)
    if not apple or not swe:
        return [f"kit missing (apple={bool(apple)} swe={bool(swe)})"]

    recorded = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.is_file() else {}
    if update:
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(build_manifest(apple, swe), indent=2,
                                       ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        recorded = json.loads(MANIFEST.read_text(encoding="utf-8"))

    errors: list[str] = []
    diverged = recorded.get("diverged", {})
    apple_only = set(recorded.get("apple_only", []))

    for name in sorted(set(apple) & set(swe)):
        if apple[name] == swe[name]:
            if name in diverged:
                errors.append(f"recorded as diverged but now identical: {name}")
            continue
        row = diverged.get(name)
        if not row:
            errors.append(f"unrecorded kit divergence: {name}")
        elif row.get("apple") != apple[name] or row.get("swe") != swe[name]:
            errors.append(f"divergence digests changed without re-review: {name}")

    for name in sorted(set(apple) - set(swe)):
        if name not in apple_only:
            errors.append(f"unrecorded apple-only skill: {name}")
    for name in sorted(set(swe) - set(apple)):
        errors.append(f"vendor-neutral kit has a skill the Apple kit lacks: {name}")
    for name in sorted(apple_only - set(apple)):
        errors.append(f"recorded apple-only skill is gone: {name}")

    for label, kit, lib in (("apple", apple, skill_digests(APPLE_LIB)),):
        if lib != kit:
            only_lib = sorted(set(lib) - set(kit))
            only_kit = sorted(set(kit) - set(lib))
            stale = sorted(n for n in set(kit) & set(lib) if kit[n] != lib[n])
            errors.append(
                f"{label} library capture is stale (missing={only_kit[:3]} "
                f"extra={only_lib[:3]} changed={stale[:3]})")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--update", action="store_true",
                        help="re-record the reviewed manifest, then report")
    args = parser.parse_args(argv)
    if not APPLE_KIT.is_dir() and not (ROOT / "apple-engineering-control").is_dir():
        # A copy of this app on its own carries no Apple kit to compare with. Inside
        # the kirocrew_apps checkout both exist, so this never relaxes the real gate.
        print("agent-system drift: not checked (standalone copy: the Apple kit is not beside this app)")
        return 0
    errors = check(update=args.update)
    apple, swe = skill_digests(APPLE_KIT), skill_digests(SWE_KIT)
    shared = set(apple) & set(swe)
    print(f"apple kit={len(apple)} vendor-neutral kit={len(swe)} shared={len(shared)} "
          f"identical={sum(apple[n] == swe[n] for n in shared)} "
          f"diverged={sum(apple[n] != swe[n] for n in shared)} "
          f"apple-only={len(set(apple) - set(swe))}")
    for error in errors:
        print(f"  FAIL {error}")
    print(f"agent-system drift: {'ok' if not errors else f'{len(errors)} problem(s)'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
