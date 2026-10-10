"""Read-only staged/live source budget. Generated artifacts cannot bypass ignore rules.

This checks Learning Protocol and its portable adapter, not unrelated projects.
It never rewrites Git history, deletes files or installs hooks.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
PREFIXES=('learning-protocol/','skills/study-pack/')


def forbidden(path):
    p=PurePosixPath(path)
    if path=='learning-protocol/output/README.md':return False
    if path.startswith(('learning-protocol/output/','learning-protocol/workspaces/')):return True
    if any(x in {'.venv','venv','node_modules','__pycache__','.pytest_cache','.ruff_cache'} for x in p.parts):return True
    if path.startswith('learning-protocol/input/') and 'sources' in p.parts:return True
    return p.suffix.lower() in {'.zip','.7z','.tar','.gz','.safetensors','.pt','.pth','.onnx','.sqlite','.db'}


def inspect(root,policy):
    root=Path(root).resolve()
    raw=subprocess.check_output(['git','-C',str(root),'ls-files','--stage','-z','--',*PREFIXES])
    entries=[];errors=[]
    for row in raw.split(b'\0'):
        if not row:continue
        meta,path=row.split(b'\t',1);mode,oid,stage=meta.decode().split()
        name=path.decode('utf-8')
        if stage!='0':errors.append('Unmerged entry: '+name);continue
        if mode=='160000':errors.append('Unexpected nested submodule: '+name);continue
        entries.append((name,oid))
    objects=subprocess.run(['git','-C',str(root),'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)'],
        input=''.join(oid+'\n' for _,oid in entries),text=True,capture_output=True,check=True).stdout.splitlines()
    sizes={}
    for line in objects:
        oid,kind,size=line.split()
        if kind!='blob':raise ValueError('Expected source blob')
        sizes[oid]=int(size)
    staged_total=0;live_total=0;largest=[]
    for name,oid in entries:
        staged=sizes[oid];p=root/name
        live=p.lstat().st_size if p.exists() or p.is_symlink() else 0
        staged_total+=staged;live_total+=live;largest.append({'path':name,'bytes':max(staged,live)})
        if forbidden(name) and name not in policy.get('retained_source_notes',[]):errors.append('Generated/private/binary artifact staged: '+name)
        ceiling=policy.get('reviewed_large_files',{}).get(name,{}).get('max_bytes',policy['max_file_bytes'])
        if max(staged,live)>ceiling:errors.append('File exceeds reviewed size budget: '+name)
    if max(staged_total,live_total)>policy['max_total_bytes']:errors.append('Tracked source exceeds component budget')
    return {'passed':not errors,'errors':errors,'tracked_files':len(entries),'staged_source_bytes':staged_total,
        'live_tracked_source_bytes':live_total,'largest_files':sorted(largest,key=lambda r:r['bytes'],reverse=True)[:8],
        'policy':policy,'scope':list(PREFIXES),'history_rewritten':False,'files_deleted':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT)
    p.add_argument('--report',type=Path);a=p.parse_args()
    policy=json.loads((a.root/'learning-protocol/repository-budget.json').read_text())
    report=inspect(a.root,policy)
    if a.report:
        destination=a.report.resolve();owner=(a.root/'learning-protocol/output').resolve()
        if owner not in destination.parents:raise ValueError('Report must stay under the owning output folder')
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
