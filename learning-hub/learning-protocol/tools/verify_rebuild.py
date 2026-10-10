"""Rebuild each authored guide twice in fresh directories and compare all bytes.

This proves same-toolchain repeatability, not independent source verification or
cross-OS PDF identity. No existing output or learner state is overwritten.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.reproducible_build import digest,environment


def verify(slugs):
    results=[]
    for slug in slugs:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',slug):raise ValueError('Invalid course name')
        if not (ROOT/'input'/slug/'study_package.json').is_file():raise FileNotFoundError(slug)
        with tempfile.TemporaryDirectory(prefix='lp-repeat-') as raw:
            root=Path(raw);documents=[]
            for name in ('first','second'):
                folder=root/name
                completed=subprocess.run([sys.executable,str(ROOT/'tools/build_docs.py'),slug,'--output-dir',str(folder)],cwd=ROOT,capture_output=True,text=True,timeout=600)
                if completed.returncode:raise RuntimeError('Rebuild failed: '+slug+'\n'+(completed.stdout+completed.stderr)[-4000:])
                documents.append(folder/'Study_Guide.docx')
            a,b=documents
            with zipfile.ZipFile(a) as za,zipfile.ZipFile(b) as zb:
                same_members=set(za.namelist())==set(zb.namelist()) and all(za.read(n)==zb.read(n) for n in za.namelist())
            result={'course':slug,'first_sha256':digest(a),'second_sha256':digest(b),
                    'identical_docx_bytes':a.read_bytes()==b.read_bytes(),'identical_members':same_members}
            results.append(result);print(json.dumps(result),flush=True)
    return {'passed':all(r['identical_docx_bytes'] for r in results),'environment':environment(),
            'results':results,'scope':'Two uncached output directories per course; same pinned compiler environment.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('courses',nargs='*');p.add_argument('--report',type=Path)
    a=p.parse_args();r=verify(a.courses or ['introduction_to_computer_vision','python_zero_to_ml_ai','german_a1_b2_researched'])
    if a.report:a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(r,indent=2)+'\n')
    raise SystemExit(0 if r['passed'] else 1)
