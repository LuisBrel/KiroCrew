#!/usr/bin/env python3
"""Strict delivered-file integrity check, including omissions, duplicates, additions and links."""
from __future__ import annotations
import argparse,json,re
from pathlib import Path
from kitlib import KIT_ROOT,sha,files,within


def verify(root: Path, manifest='SHA256SUMS.txt') -> list[str]:
    root=root.resolve();errors=[];expected={}
    try:lines=within(root,manifest).read_text(encoding='utf-8').splitlines()
    except (OSError,ValueError):return ['Checksum manifest missing/unsafe']
    for line in lines:
        if not line:continue
        try:
            digest,rel=line.split('  ',1)
            if not re.fullmatch(r'[0-9a-f]{64}',digest) or rel in expected or rel==manifest:raise ValueError('Invalid/duplicate manifest entry')
            expected[rel]=digest;path=within(root,rel)
            if not path.is_file() or sha(path)!=digest:errors.append('Hash mismatch: '+rel)
        except (ValueError,OSError):errors.append('Malformed/missing/unsafe manifest row: '+line[:180])
    if not expected:errors.append('Manifest is empty')
    try:
        actual={p.relative_to(root).as_posix() for p in files(root)}-{manifest}
        errors.extend('Unlisted delivered file: '+x for x in sorted(actual-set(expected)))
        errors.extend('Missing delivered file: '+x for x in sorted(set(expected)-actual))
    except (OSError,ValueError) as exc:errors.append(str(exc))
    return errors
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=KIT_ROOT);a=p.parse_args();errors=verify(a.root)
    print(json.dumps({'delivery_integrity':'failed' if errors else 'passed','errors':errors,'note':'Expected to fail after intentional source edits. Local build/cache/evidence under .local is excluded.'},indent=2));raise SystemExit(bool(errors))
