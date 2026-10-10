#!/usr/bin/env python3
"""Read-only target inspection. Does not execute a project build or print remote credentials."""
import argparse,json,os,subprocess
from pathlib import Path
from urllib.parse import urlsplit

def inspect(root, trust_repo=False):
    root=root.expanduser().resolve()
    if not root.is_dir():raise ValueError('Target must be an existing directory')
    def git(*args):
        p=subprocess.run(['git','-c','core.fsmonitor=false','-c','core.hooksPath=/dev/null','-C',str(root),*args],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=10,env={**os.environ,'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'})
        return p.stdout.strip() if p.returncode==0 else None
    top=git('rev-parse','--show-toplevel')
    remote=git('remote','get-url','origin');safe=None
    if remote:
        if '://' in remote:
            u=urlsplit(remote);safe=f'{u.scheme}://{u.hostname}{u.path}'
        elif ':' in remote and '@' in remote:safe=remote.split('@',1)[1]
        else:safe='local_or_nonstandard_remote_not_displayed'
    candidates=[];instructions=[]
    for base,dirs,names in os.walk(root,followlinks=False):
        dirs[:]=[d for d in dirs if d not in {'.git','.build','node_modules','.local','.apple-kit','DerivedData'} and not (Path(base)/d).is_symlink()]
        for d in list(dirs):
            if d.endswith(('.xcodeproj','.xcworkspace')):candidates.append(str((Path(base)/d).relative_to(root)));dirs.remove(d)
        for n in names:
            if n in {'Package.swift','project.yml'}:candidates.append(str((Path(base)/n).relative_to(root)))
            if n in {'AGENTS.md','AGENTS.override.md','CLAUDE.md'}:instructions.append(str((Path(base)/n).relative_to(root)))
    return {'repo_root':str(root),'git_root':top,'origin_redacted':safe,'revision':git('rev-parse','HEAD'),'working_tree_status':git('status','--short') if trust_repo else None,
            'project_candidates':sorted(candidates),'instruction_files':sorted(instructions),'code_trust_reviewed':trust_repo,'note':'Default avoids git status: repository filters may execute code. Use --trust-repo only after review. Schemes/destinations remain unselected.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('--trust-repo',action='store_true',help='Permit git status after reviewing repository configuration and filters');a=p.parse_args()
    try: print(json.dumps(inspect(a.repo,a.trust_repo),indent=2))
    except (ValueError,OSError,subprocess.TimeoutExpired) as e:p.exit(2,str(e)+'\n')
