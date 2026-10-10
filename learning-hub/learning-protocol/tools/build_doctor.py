"""Read-only checks for the pinned guide compiler and an optional office renderer."""
from __future__ import annotations
import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tomllib
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from tools.reproducible_build import environment,renderer_identity


def check(root=ROOT,office=None):
    root=Path(root);errors=[]
    expected=(root/'.python-version').read_text().strip() if (root/'.python-version').is_file() else None
    if not expected:errors.append('Missing pinned Python version')
    elif platform.python_version()!=expected:errors.append('Use Python '+expected+'; active '+platform.python_version())
    if not (root/'uv.lock').is_file():errors.append('Missing uv.lock')
    config=tomllib.loads((root/'pyproject.toml').read_text())
    versions={}
    for requirement in config.get('project',{}).get('dependencies',[]):
        if '==' not in requirement:errors.append('Unpinned direct dependency: '+requirement);continue
        name,version=requirement.split('==',1)
        try:actual=metadata.version(name)
        except metadata.PackageNotFoundError:actual='missing'
        versions[name]=actual
        if actual!=version:errors.append(name+': expected '+version+', active '+actual)
    result={'passed':not errors,'errors':errors,'dependencies':versions,'python':platform.python_version()}
    if office:
        try:result['renderer']=renderer_identity(office,root=root)
        except (OSError,ValueError,subprocess.SubprocessError) as exc:errors.append('Renderer unavailable: '+str(exc))
    result['passed']=not errors
    return result


def require(root=ROOT):
    result=check(root)
    if not result['passed']:
        raise SystemExit('Build environment not qualified. Run uv sync --locked, then uv run --locked. '+ '; '.join(result['errors']))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--office');a=p.parse_args()
    r=check(office=a.office);print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
