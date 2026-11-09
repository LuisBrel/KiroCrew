"""Read-only staged-file check; no Git writes, hooks, downloads or Actions changes.

Protects the Venture Research experiment component from accidental heavy/private
runtime artifacts. It is an explicit release check, not a substitute for review.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path, PurePosixPath
import subprocess

SCOPE = 'venture-control/modules/research/research_improvement'
MAX_SOURCE_BYTES = 1024 * 1024
FORBIDDEN_SUFFIXES = ('.safetensors','.ckpt','.pt','.pth','.npy','.npz','.bin','.gguf',
                      '.zip','.tar','.tar.gz','.tar.xz','.parquet','.sqlite','.db',
                      '.mp4','.mov','.wav','.pkl','.pickle')
FORBIDDEN_PARTS = {'output','outputs','runs','checkpoints','datasets','node_modules',
                   '.venv','__pycache__','.pytest_cache','.env'}


def inspect_entries(entries):
    findings = []
    for e in entries:
        path = e['path']; p = PurePosixPath(path)
        if e['mode'] not in ('100644','100755'):
            findings.append({'path':path,'reason':'link-or-submodule'})
        if type(e['bytes']) is not int or e['bytes']<0 or e['bytes']>MAX_SOURCE_BYTES:
            findings.append({'path':path,'reason':'source-size-limit'})
        if any(part in FORBIDDEN_PARTS for part in p.parts) or p.name.startswith('.env.'):
            findings.append({'path':path,'reason':'runtime-or-private-path'})
        if p.name.lower().endswith(FORBIDDEN_SUFFIXES) or '.b64.part' in p.name.lower():
            findings.append({'path':path,'reason':'heavy-or-encoded-artifact'})
    return findings


def check(root):
    root=Path(root).expanduser().resolve(strict=True)
    def git(*args):
        return subprocess.run(['git','-C',str(root),*args],check=True,capture_output=True,timeout=15).stdout
    if Path(git('rev-parse','--show-toplevel').decode().strip()).resolve()!=root:
        raise ValueError('Supply exact repository root')
    records=[]
    for line in git('ls-files','--stage','-z','--',SCOPE).split(b'\0'):
        if not line:continue
        header,path=line.split(b'\t',1);mode,oid,stage=header.decode().split()
        if stage!='0':raise ValueError('Resolve staged conflicts before release')
        size=int(git('cat-file','-s',oid))
        records.append({'path':path.decode('utf8'),'mode':mode,'bytes':size,'blob':oid})
    if not records:raise ValueError('No tracked research source in this checkout')
    findings=inspect_entries(records)
    return {'schema':'venture.source-hygiene.v1','status':'blocked' if findings else 'passed',
            'scope':SCOPE,'files_checked':len(records),'findings':findings,
            'secrets_scanned':False,'runtime_verified':False,'git_changed':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,required=True)
    args=p.parse_args(argv)
    try:report=check(args.repo)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        report={'status':'blocked','reason':type(exc).__name__,'git_changed':False}
    print(json.dumps(report,indent=2));return 0 if report['status']=='passed' else 1

if __name__=='__main__':raise SystemExit(main())
