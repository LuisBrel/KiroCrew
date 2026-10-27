#!/usr/bin/env python3
"""Let oMLX use Bolt's bundled LiLiCorr drafter (local patch).

oMLX 0.7.2 gates DFlash behind a hardcoded model-type allowlist in
``omlx/utils/model_loading.py``:

    _DFLASH_BATCHED_MODEL_TYPES = {
        "vlm": ("qwen3_5", ..., "muse_glimmer"),
        "batched": (...),
    }

Bolt is ``nemotron_h_nano_omni`` and is served by the ``vlm`` engine, so it is
not on that list and oMLX logs "DFlash is not supported ... loading without
DFlash". The machinery itself works: with the type added, oMLX loads the
drafter ("DFlash drafter loaded ... block=8 adaptive=True") and acceptance is
~85% on code generation.

Measured on the Mac Studio M4 Max, identical prompt, 400 output tokens:
    without drafter  58.9 tok/s   wall 9.2 s
    with drafter     85.2 tok/s   wall 7.2 s   (84.8% acceptance)

This patches a HOMEBREW PACKAGE, so `brew upgrade omlx` removes it. Re-run after
every upgrade; ``--check`` exits non-zero when the patch is missing.

    python3 runtime/qwen/omlx-dflash-patch.py            # apply (idempotent)
    python3 runtime/qwen/omlx-dflash-patch.py --check    # 0 = applied
    python3 runtime/qwen/omlx-dflash-patch.py --revert   # restore the pristine copy

Revert works by restoring ``<file>.kirocrew-orig``, taken once on first apply.
That is deliberate: surgically re-editing a nested tuple is how an earlier
version of this script produced a malformed allowlist.
"""
from __future__ import annotations

import glob
import pathlib
import shutil
import sys

MODEL_TYPE = "nemotron_h_nano_omni"
ANCHOR = '        "muse_glimmer",\n    ),'
BLOCK = (
    '        "muse_glimmer",\n'
    "        # LOCAL PATCH (Kiro Crew): the allowlist omits this model type even\n"
    "        # though the bundled drafter loads and is ~85% accepted; see\n"
    "        # Local Models omlx-dflash-patch.py.\n"
    f'        "{MODEL_TYPE}",\n'
    "    ),"
)


def find_targets() -> list[pathlib.Path]:
    return [
        pathlib.Path(p)
        for p in glob.glob(
            "/opt/homebrew/Cellar/omlx/*/libexec/lib/python*/site-packages/"
            "omlx/utils/model_loading.py"
        )
    ]


def backup_for(path: pathlib.Path) -> pathlib.Path:
    return path.with_suffix(path.suffix + ".kirocrew-orig")


def is_patched(text: str) -> bool:
    return MODEL_TYPE in text


def apply(path: pathlib.Path) -> str:
    text = path.read_text()
    if is_patched(text):
        return "already patched"
    if ANCHOR not in text:
        raise SystemExit(
            f"{path}: allowlist anchor not found -- oMLX changed its layout; "
            "inspect _DFLASH_BATCHED_MODEL_TYPES by hand"
        )
    bak = backup_for(path)
    if not bak.exists():
        shutil.copy2(path, bak)
    path.write_text(text.replace(ANCHOR, BLOCK, 1))
    return "patched"


def revert(path: pathlib.Path) -> str:
    bak = backup_for(path)
    if not bak.exists():
        return "no pristine copy to restore"
    shutil.copy2(bak, path)
    return "reverted"


def main() -> int:
    mode = sys.argv[1] if len(sys.argv) > 1 else "--apply"
    targets = find_targets()
    if not targets:
        print("no omlx install found under /opt/homebrew/Cellar/omlx", file=sys.stderr)
        return 2
    missing = 0
    for path in targets:
        if mode == "--check":
            ok = is_patched(path.read_text())
            print(("applied: " if ok else "MISSING: ") + str(path))
            missing += 0 if ok else 1
        elif mode == "--revert":
            print(f"{revert(path)}: {path}")
        else:
            print(f"{apply(path)}: {path}")
    return 1 if (mode == "--check" and missing) else 0


if __name__ == "__main__":
    raise SystemExit(main())
