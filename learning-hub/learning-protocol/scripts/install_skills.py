#!/usr/bin/env python3
"""Install KopfSprung skill folders into an Agent Skills root."""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from _common import expand


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skills-root', default='~/.agents/skills')
    parser.add_argument('--force', action='store_true', help='Replace existing skill folders after backing them up')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    package_root = Path(__file__).resolve().parents[1]
    source_root = package_root / 'skills'
    target_root = expand(args.skills_root)
    target_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    installed = skipped = 0

    for source in sorted(p for p in source_root.iterdir() if p.is_dir() and (p / 'SKILL.md').exists()):
        target = target_root / source.name
        if target.exists():
            if not args.force:
                print(f'SKIP existing: {target} (use --force to replace)')
                skipped += 1
                continue
            backup = target_root / '.kopfsprung-backups' / f'{source.name}-{stamp}'
            print(f'BACKUP {target} -> {backup}')
            if not args.dry_run:
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(target), str(backup))
        print(f'INSTALL {source.name} -> {target}')
        if not args.dry_run:
            shutil.copytree(source, target)
        installed += 1

    print(f'Installed: {installed}; skipped: {skipped}; root: {target_root}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
