#!/usr/bin/env python3
"""Run portability checks for control characters, relative links, caches, and shell syntax."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TEXT_SUFFIXES={'.md','.txt','.py','.json','.yaml','.yml','.toml','.sh','.ps1','.rst','.adoc','.asciidoc',''}
LINK_RE=re.compile(r'\[([^\]]+)\]\(([^)]+)\)')


def main()->int:
    errors=[]; warnings=[]
    for p in ROOT.rglob('*'):
        if p.is_dir() and p.name=='__pycache__': errors.append(f'cache directory present: {p.relative_to(ROOT)}')
        if not p.is_file() or '__pycache__' in p.parts or p.suffix.lower() not in TEXT_SUFFIXES: continue
        data=p.read_bytes()
        bad=[(i,b) for i,b in enumerate(data) if b<32 and b not in (9,10,13)]
        if bad: errors.append(f'unexpected control character(s) in {p.relative_to(ROOT)}: {bad[:5]}')
        if b'\r\n' in data: warnings.append(f'CRLF line endings: {p.relative_to(ROOT)}')
        if p.suffix.lower()=='.md':
            text=data.decode('utf-8',errors='replace')
            for _,target in LINK_RE.findall(text):
                target=target.split('#',1)[0]
                if not target or '://' in target or target.startswith(('mailto:','data:','#')): continue
                q=(p.parent/target).resolve()
                try: q.relative_to(ROOT.resolve())
                except ValueError: continue
                if not q.exists(): errors.append(f'broken relative link in {p.relative_to(ROOT)} -> {target}')
    bash=shutil.which('bash')
    shell_files=sorted(ROOT.rglob('*.sh'))
    if bash:
        for p in shell_files:
            result=subprocess.run([bash,'-n',str(p)],capture_output=True,text=True)
            if result.returncode: errors.append(f'bash syntax error in {p.relative_to(ROOT)}: {result.stderr.strip()}')
    elif shell_files: warnings.append('bash unavailable; shell syntax not checked')
    for w in warnings: print('WARNING:',w)
    for e in errors: print('ERROR:',e)
    if errors: print(f'FAILED with {len(errors)} error(s).'); return 1
    print(f'PASS: portability checks ({len(shell_files)} shell scripts, {len(warnings)} warning(s)).'); return 0

if __name__=='__main__': raise SystemExit(main())
