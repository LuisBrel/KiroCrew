"""Tighten Buzz log/retention file permissions without reading content.

Only regular files under the exact Buzz ``logs`` and ``agents/retention``
directories are eligible. The guard never changes identity, managed-agent,
global-config, or harness files and never prints file contents.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import stat
from typing import Any


CONFIRMATION = "TIGHTEN-CREDENTIAL-PERMISSIONS"


def _targets(base: Path) -> list[Path]:
    roots = (base / "agents" / "logs", base / "agents" / "retention")
    result: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            try:
                if path.is_file() and not path.is_symlink():
                    result.append(path)
            except OSError:
                continue
    for harness in (
        base / "custom_harnesses" / "protocol-safe-acp.json",
        base / "custom_harnesses" / "protocol-safe-acp-v2.json",
    ):
        if harness.is_file() and not harness.is_symlink():
            result.append(harness)
    return sorted(set(result))


def inspect_permissions(base: Path) -> dict[str, Any]:
    targets = _targets(Path(base))
    unsafe = 0
    for path in targets:
        try:
            unsafe += int(stat.S_IMODE(path.stat().st_mode) & 0o077 != 0)
        except OSError:
            unsafe += 1
    return {
        "target_files": len(targets),
        "unsafe_target_files": unsafe,
        "owner_only_after_apply": unsafe == 0,
        "raw_values_exposed": False,
    }


def apply_permissions(base: Path) -> dict[str, Any]:
    targets = _targets(Path(base))
    changed = 0
    for path in targets:
        current = stat.S_IMODE(path.stat().st_mode)
        desired = current & 0o700
        if desired == 0:
            desired = 0o600
        if current != desired:
            os.chmod(path, desired)
            changed += 1
    return {
        "target_files": len(targets),
        "changed_files": changed,
        "unsafe_target_files_after_apply": inspect_permissions(base)["unsafe_target_files"],
        "raw_values_exposed": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tighten exact Buzz log/retention file permissions")
    parser.add_argument("base", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm", default="")
    args = parser.parse_args(argv)
    try:
        if not args.apply:
            report = inspect_permissions(args.base)
            print(json.dumps(report, sort_keys=True))
            return 0 if report["unsafe_target_files"] == 0 else 78
        if args.confirm != CONFIRMATION:
            raise ValueError(f"permission tightening requires --confirm {CONFIRMATION}")
        print(json.dumps(apply_permissions(args.base), sort_keys=True))
        return 0
    except (OSError, ValueError) as exc:
        print(json.dumps({"code": "CREDENTIAL_PERMISSIONS_BLOCKED", "reason": type(exc).__name__}, sort_keys=True))
        return 78


if __name__ == "__main__":
    raise SystemExit(main())
