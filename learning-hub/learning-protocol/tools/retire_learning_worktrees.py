"""Safely retire explicitly selected, clean Learning Protocol worktrees.

Never auto-runs during a build. Verify remote commit retention, archive ignored
non-cache files with readback hashes, recheck cleanliness, then remove the tree.
The main checkout and unrelated/nested projects are not cleanup candidates.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile
from datetime import datetime,timezone
# learning-hub/learning-protocol/tools -> the kirocrew_apps repository root.
ROOT=Path(__file__).resolve().parents[3]
PROTOCOL=Path(__file__).resolve().parents[1]
CACHE_DIRS={'.venv','venv','__pycache__','.pytest_cache','.ruff_cache','.mypy_cache'}


def git(root,*args):
    return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def _running_commands():
    """(pid, executable or command line) of every running process: ps on POSIX, CIM on Windows.

    Windows has no ps, so the active-executable guard below used to stop retire() there with
    FileNotFoundError. ExecutablePath is the process image, the same thing ps' command starts with."""
    if os.name=='nt':
        script=('[Console]::OutputEncoding=[Text.Encoding]::UTF8;'
                'Get-CimInstance Win32_Process | Select-Object ProcessId,ExecutablePath,CommandLine | ConvertTo-Json -Compress')
        out=subprocess.check_output(['powershell','-NoProfile','-NonInteractive','-Command',script],timeout=120)
        rows=json.loads(out.decode('utf-8-sig').strip() or '[]')
        rows=rows if isinstance(rows,list) else [rows]
        return [(str(r.get('ProcessId')),r.get('ExecutablePath') or (r.get('CommandLine') or '').lstrip('"')) for r in rows]
    running=subprocess.check_output(['ps','-axo','pid=,command='],text=True)
    return [tuple(bits) for bits in (line.strip().split(None,1) for line in running.splitlines()) if len(bits)==2]


def inspect(root,path,remote_refs):
    root=Path(root).resolve();path=Path(path)
    if path.is_symlink():raise ValueError('Do not retire symlink paths')
    path=path.resolve()
    # Compared as resolved paths: git prints C:/forward/slashes on Windows, so the old string
    # comparison refused every registered worktree there.
    registered={Path(line[9:]).resolve() for line in git(root,'worktree','list','--porcelain').splitlines() if line.startswith('worktree ')}
    if path==root or path not in registered or not path.name.startswith('learning-protocol-'):
        raise ValueError('Only an explicitly selected secondary Learning Protocol worktree is allowed')
    if Path(git(path,'rev-parse','--git-common-dir')).resolve() != (root/'.git').resolve():
        raise ValueError('Different repository common directory')
    if git(path,'status','--porcelain=v1','--untracked-files=all'):
        raise ValueError('Uncommitted or untracked non-ignored data must be reconciled first')
    commit=git(path,'rev-parse','HEAD')
    retained=[line.split('\t',1)[1] for line in remote_refs.splitlines() if line.startswith(commit+'\t')]
    if not retained:raise ValueError('Commit does not have a verified remote ref')
    ignored=git(path,'ls-files','--others','--ignored','--exclude-standard','-z').split('\0')
    files=[];regenerable=0
    for name in ignored:
        if not name:continue
        relative=Path(name)
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('Unsafe ignored path')
        if any(p in CACHE_DIRS or p.endswith('.egg-info') for p in relative.parts) or relative.name=='.DS_Store' or relative.suffix=='.pyc':
            regenerable+=1;continue
        source=path/relative
        if source.is_symlink():files.append({'path':name,'symlink':os.readlink(source)})
        elif source.is_file():files.append({'path':name,'bytes':source.stat().st_size,'sha256':sha(source)})
        else:raise ValueError('Unsupported ignored file type: '+name)
    return {'path':str(path),'commit':commit,'remote_refs':retained,'files':files,'regenerable_cache_files':regenerable}


def retire(root,record,directory):
    path=Path(record['path']);directory=Path(directory)
    if path==Path(root).resolve() or path in directory.resolve().parents:
        raise ValueError('Archive must be outside the retired worktree')
    directory.mkdir(parents=True,exist_ok=True)
    archive=directory/(path.name+'-'+record['commit'][:12]+'.tar.gz')
    if archive.exists():raise FileExistsError('Existing preservation archive must not be replaced')
    inside=os.path.normcase(str(path)+os.sep)
    for pid,command in _running_commands():
        if os.path.normcase(command).startswith(inside):
            raise ValueError('An active executable still uses this worktree: PID '+pid)
    temporary=archive.with_suffix('.building')
    try:
        with tarfile.open(temporary,'x:gz',compresslevel=6) as tar:
            for item in record['files']:tar.add(path/item['path'],arcname=item['path'],recursive=False)
        with tarfile.open(temporary,'r:gz') as tar:
            for item in record['files']:
                member=tar.getmember(item['path'])
                if 'symlink' in item:
                    if not member.issym() or member.linkname!=item['symlink']:raise ValueError('Symlink archive mismatch')
                else:
                    h=hashlib.sha256();stream=tar.extractfile(member)
                    for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
                    if h.hexdigest()!=item['sha256']:raise ValueError('Preservation hash mismatch')
        temporary.rename(archive)
    finally:temporary.unlink(missing_ok=True)
    if git(path,'status','--porcelain=v1','--untracked-files=all') or git(path,'rev-parse','HEAD')!=record['commit']:
        raise ValueError('Worktree changed while it was being preserved; no removal performed')
    current=inspect(root,path,'\n'.join(record['commit']+'\t'+ref for ref in record['remote_refs']))
    if current['files']!=record['files']:
        raise ValueError('Ignored data changed during backup; no removal performed')
    receipt={**record,'archive':str(archive),'archive_sha256':sha(archive),'archive_verified':True,
             'removed':False,'generated_cache_only_discarded':True}
    manifest=archive.with_suffix('.manifest.json');manifest.write_text(json.dumps(receipt,indent=2)+'\n')
    subprocess.run(['git','-C',str(root),'worktree','remove','--force',str(path)],check=True)
    receipt['removed']=not path.exists();manifest.write_text(json.dumps(receipt,indent=2)+'\n')
    return {k:v for k,v in receipt.items() if k!='files'}|{'preserved_files':len(record['files'])}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('worktrees',nargs='+',type=Path)
    p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--remote',default='agents')
    p.add_argument('--apply',action='store_true');p.add_argument('--archive-dir',type=Path)
    a=p.parse_args();root=a.root.resolve()
    # Resolved paths, as in inspect(): git prints C:/forward/slashes on Windows.
    if Path(git(root,'rev-parse','--show-toplevel')).resolve()!=root:p.error('Root must be the primary repository directory')
    refs=git(root,'ls-remote',a.remote)
    plan=[inspect(root,path,refs) for path in a.worktrees]
    directory=a.archive_dir or PROTOCOL/'output/_retired_worktrees'/datetime.now(timezone.utc).strftime('%Y%m%d')
    results=[retire(root,record,directory) if a.apply else {k:v for k,v in record.items() if k!='files'}|{'files_to_preserve':len(record['files'])} for record in plan]
    print(json.dumps({'applied':a.apply,'worktrees':results,'unrelated_worktrees_changed':False},indent=2))


if __name__=='__main__':main()
