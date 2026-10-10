#!/usr/bin/env python3
"""Preview optional Claude skill links; Codex/Cursor use the canonical .agents path."""
import argparse,json,os
from pathlib import Path
from kitlib import KIT_ROOT,load,no_symlink_ancestors

def install(client,repo,apply=False,kit=KIT_ROOT):
    if client not in {'claude','codex','cursor'}:raise ValueError('Unknown client')
    repo=no_symlink_ancestors(repo.expanduser());kit=kit.resolve()
    if not repo.is_dir():raise ValueError('Repository does not exist')
    if not kit.is_relative_to(repo.resolve()):raise ValueError('Kit must be inside the repository; first use bootstrap new/attach')
    if client in {'codex','cursor'}:
        return {'client':client,'actions':[],'note':'Use existing .agents/skills and AGENTS.md; do not create duplicate client paths. Verify actual discovery.'}
    plans=[]
    for s in load(kit/'.agents/registry.json')['skills']:
        dest=repo/'.claude/skills'/s['name'];source=kit/s['path'].rsplit('/',1)[0]
        # An existing identical symlink is idempotent, anything else is a conflict.
        if dest.is_symlink() and dest.resolve()==source.resolve():continue
        no_symlink_ancestors(dest)
        if dest.exists():raise ValueError('Client skill conflict: '+str(dest))
        plans.append((dest,source))
    if apply:
        for dest,source in plans:dest.parent.mkdir(parents=True,exist_ok=True);dest.symlink_to(os.path.relpath(source,dest.parent),target_is_directory=True)
    return {'client':client,'applied':apply,'links':[str(d.relative_to(repo)) for d,_ in plans], 'note':'No client settings changed. Verify discovery and duplicates in the running client.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--client',choices=['claude','codex','cursor'],required=True);p.add_argument('--repo',type=Path,required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    try:print(json.dumps(install(a.client,a.repo,a.apply),indent=2))
    except (ValueError,OSError) as e:p.exit(2,str(e)+'\n')
