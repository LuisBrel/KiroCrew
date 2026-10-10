#!/usr/bin/env python3
"""Developer packaging tool: explicit checksum refresh and deterministic ZIP.

Does not install, execute agents, publish, or change project data. Outputs must
be outside the application source. Run validation again after changing source.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import zipfile

ROOT=Path(__file__).resolve().parents[1]
IGNORED={'__pycache__','.pytest_cache','.git','.mypy_cache','.ruff_cache'}
FORBIDDEN={'.app_secret','.env','studio.sqlite3','controller.lock'}
#: SQLite sidecars hold the most recent un-checkpointed writes, i.e. private
#: project bytes. ``p.suffix`` is the whole tail (``studio.sqlite3-wal``), so the
#: ``.sqlite3``/``.db`` suffix test below never matched them.
SQLITE_SIDECAR=re.compile(r'\.(?:sqlite3?|db)-(?:wal|shm|journal)$')


def inventory(root: Path=ROOT) -> dict[str,str]:
    result={}
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root)
        if any(x in IGNORED for x in rel.parts) or p.name=='.coverage' or p.name.startswith('.coverage.'):continue
        if p.is_symlink():raise ValueError('Release symlinks are not allowed: '+str(rel))
        if p.is_dir():continue
        if not stat.S_ISREG(p.stat().st_mode):raise ValueError('Only regular release files are allowed: '+str(rel))
        if (p.name in FORBIDDEN or p.name.startswith('studio.sqlite3') or SQLITE_SIDECAR.search(p.name)
                or any(x in rel.parts for x in ('node_modules','.venv')) or p.suffix in ('.sqlite3','.db','.pyc')):
            raise ValueError('Runtime/private/generated file cannot enter release: '+str(rel))
        if p.name=='SHA256SUMS.json':continue
        result[rel.as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def refresh(root: Path=ROOT):
    items=inventory(root);target=root/'SHA256SUMS.json'
    target.write_text(json.dumps(items,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return items


def build(output: Path, root: Path=ROOT):
    output=output.expanduser().absolute()
    if output.resolve().is_relative_to(root.resolve()):raise ValueError('Choose a ZIP path outside the application source.')
    if output.exists() or output.is_symlink():raise ValueError('Output already exists; no release is overwritten.')
    items=inventory(root)
    if json.loads((root/'SHA256SUMS.json').read_text())!=items:raise ValueError('Checksums are stale. Refresh explicitly and rerun the validation suite.')
    created=False
    try:
        with output.open('xb') as raw:
            created=True
            with zipfile.ZipFile(raw,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
                for name in sorted([*items,'SHA256SUMS.json']):
                    info=zipfile.ZipInfo('research-studio/'+name,date_time=(2026,9,17,0,0,0))
                    info.compress_type=zipfile.ZIP_DEFLATED;info.create_system=3;info.external_attr=(stat.S_IFREG|0o644)<<16
                    data=(root/name).read_bytes()
                    if name in items and hashlib.sha256(data).hexdigest()!=items[name]:raise ValueError('File changed during packaging: '+name)
                    z.writestr(info,data,compresslevel=9)
        with zipfile.ZipFile(output) as z:
            if z.testzip() is not None:raise ValueError('ZIP CRC validation failed.')
    except BaseException:
        if created:output.unlink(missing_ok=True)
        raise
    return {'archive':str(output),'files':len(items)+1,'bytes':output.stat().st_size,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'note':'Archive integrity, not functionality or authenticity. Run the clean-extraction test suite.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--refresh-checksums',action='store_true');p.add_argument('--output',type=Path);a=p.parse_args()
    try:
        if a.refresh_checksums:print(json.dumps({'checksummed_files':len(refresh())}))
        if a.output:print(json.dumps(build(a.output),indent=2))
        if not a.output and not a.refresh_checksums:p.error('Choose --refresh-checksums and/or --output.')
    except (ValueError,OSError,KeyError) as e:p.exit(1,str(e)+'\n')
if __name__=='__main__':main()
