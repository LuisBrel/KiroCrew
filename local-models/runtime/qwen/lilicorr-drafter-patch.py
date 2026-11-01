#!/usr/bin/env python3
"""Keep Bolt's LiLiCorr selector compatible with oMLX's DFlash adapter.

oMLX may execute the model's remote-code module more than once under distinct
module names. The drafter wrapper originally compared class identity, so a
selector from the second module load bypassed the LiLiCorr adaptation and
reached oMLX's DFlash2 selector, which requires attributes LiLiCorr does not
have. A process marker on the selector is stable across duplicate module loads.

    python3 lilicorr-drafter-patch.py --check
    python3 lilicorr-drafter-patch.py --apply
    python3 lilicorr-drafter-patch.py --revert
"""

from __future__ import annotations

import argparse
import pathlib
import shutil
import sys

HOME = pathlib.Path.home()
TARGETS = (
    HOME
    / "models"
    / "omlx"
    / "nemotron-3.5-bolt-74b-a9b"
    / "dflash"
    / "lilicorr_draft.py",
    HOME
    / "models"
    / "nemotron-3.5-bolt-mlx-lilicorr"
    / "dflash"
    / "lilicorr_draft.py",
)
ANCHOR = "    successor_codebook = None\n"
MARKER = "    _kirocrew_lilicorr = True\n"
OLD_CHECK = "isinstance(selector, LiLiCorrSelector)"
NEW_CHECK = 'getattr(selector, "_kirocrew_lilicorr", False)'


def backup_for(path: pathlib.Path) -> pathlib.Path:
    return path.with_suffix(path.suffix + ".kirocrew-orig")


def is_patched(text: str) -> bool:
    return (
        MARKER in text
        and OLD_CHECK not in text
        and text.count(NEW_CHECK) >= 2
    )


def apply(path: pathlib.Path) -> str:
    text = path.read_text(encoding="utf-8")
    if is_patched(text):
        return "already patched"
    if ANCHOR not in text or text.count(OLD_CHECK) != 2:
        raise RuntimeError(
            f"{path}: LiLiCorr patch anchors changed; refusing to start an "
            "incompatible drafter"
        )
    backup = backup_for(path)
    # Refresh the backup if the model repository replaced the drafter.
    shutil.copy2(path, backup)
    text = text.replace(ANCHOR, ANCHOR + MARKER, 1)
    text = text.replace(OLD_CHECK, NEW_CHECK)
    path.write_text(text, encoding="utf-8")
    if not is_patched(path.read_text(encoding="utf-8")):
        raise RuntimeError(f"{path}: patch did not verify after writing")
    return "patched"


def revert(path: pathlib.Path) -> str:
    backup = backup_for(path)
    if not backup.exists():
        return "no backup"
    shutil.copy2(backup, path)
    return "reverted"


def existing_targets() -> list[pathlib.Path]:
    found: list[pathlib.Path] = []
    seen: set[pathlib.Path] = set()
    for target in TARGETS:
        try:
            resolved = target.resolve()
        except OSError:
            continue
        if target.is_file() and resolved not in seen:
            found.append(target)
            seen.add(resolved)
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--revert", action="store_true")
    args = parser.parse_args()

    targets = existing_targets()
    if not targets:
        print("LiLiCorr drafter not installed")
        return 0

    failed = 0
    for path in targets:
        try:
            if args.check:
                ok = is_patched(path.read_text(encoding="utf-8"))
                print(("applied: " if ok else "MISSING: ") + str(path))
                failed += 0 if ok else 1
            elif args.revert:
                print(f"{revert(path)}: {path}")
            else:
                print(f"{apply(path)}: {path}")
        except (OSError, RuntimeError, UnicodeError) as exc:
            print(str(exc), file=sys.stderr)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
