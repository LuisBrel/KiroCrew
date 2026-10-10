#!/usr/bin/env python3
"""Read-only v2/v2.1 -> current migration plan. Never overwrites customized project/steering files.

Exit 0: no conflicts. 2: conflicts or an error. 3: this kit ships no baseline manifest for
the selected version (true of the KiroCrew app package), so no three-way report is possible.
"""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
from kitlib import KIT_ROOT,sha,within


class BaselineMissing(ValueError):
    """A manifest the three-way report needs is not shipped with this kit."""


def manifest(path):
    result={}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line:
            h,rel=line.split('  ',1)
            if rel in result:raise ValueError('Duplicate manifest entry')
            result[rel]=h
    return result


def report(old:Path,new:Path=KIT_ROOT,baseline_version=None):
    old=old.expanduser().resolve();new=new.resolve()
    if old==new:raise ValueError('Old and new kit roots must differ')
    if baseline_version is None:
        info=old/'PACKAGE.json'
        if info.is_symlink():raise ValueError('Refusing symlinked old package metadata')
        baseline_version=json.loads(info.read_text(encoding='utf-8')).get('version') if info.exists() else '2.0.0'
    if baseline_version not in {'2.0.0','2.1.0'}:raise ValueError('Unsupported baseline; select a reviewed 2.0.0 or 2.1.0 baseline explicitly')
    baseline_path=new/('migration/v'+baseline_version+'-SHA256SUMS.txt')
    if not baseline_path.is_file():
        raise BaselineMissing('No v'+baseline_version+' baseline is shipped with this kit: '+baseline_path.relative_to(new).as_posix()
                              +' is missing, so a three-way upgrade report cannot be built. Restore the reviewed v2.0.0/v2.1.0 '
                              'manifests from the upstream Apple Protocol release (an owner network step), or compare the old '
                              'kit by hand against SHA256SUMS.txt.')
    if not (new/'SHA256SUMS.txt').is_file():
        raise BaselineMissing('This kit has no SHA256SUMS.txt manifest of its own; reseal it before an upgrade report.')
    baseline=manifest(baseline_path)
    upgraded=manifest(new/'SHA256SUMS.txt')
    rows=[]
    for rel in sorted(set(baseline)|set(upgraded)):
        if rel=='SHA256SUMS.txt':continue
        path=old/rel
        try:
            existing=sha(within(old,rel)) if path.exists() or path.is_symlink() else None
        except (ValueError,OSError):rows.append({'path':rel,'action':'conflict_unsafe_path'});continue
        before=baseline.get(rel);after=upgraded.get(rel)
        if existing==after:action='already_current'
        elif before is None:action='add' if existing is None else 'conflict_new_path'
        elif existing!=before:action='conflict_local_change_or_removal'
        elif after is None:action='retire_after_review'
        else:action='replace_unmodified_v2_file'
        rows.append({'path':rel,'action':action})
    return {'baseline_version':baseline_version,'read_only':True,'old_kit':str(old),'new_kit':str(new),'conflicts':[r for r in rows if r['action'].startswith('conflict')],'files':rows,'note':'Keep .git, .local, owner decisions, app changes and evidence. Review a Git diff/backup before selective migration; no automatic destructive merge exists.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--old-kit',required=True,type=Path);p.add_argument('--baseline-version',choices=['2.0.0','2.1.0']);a=p.parse_args()
    try:r=report(a.old_kit,baseline_version=a.baseline_version);print(json.dumps(r,indent=2));raise SystemExit(2 if r['conflicts'] else 0)
    except BaselineMissing as exc:print(str(exc),file=sys.stderr);raise SystemExit(3)
    except (OSError,ValueError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
