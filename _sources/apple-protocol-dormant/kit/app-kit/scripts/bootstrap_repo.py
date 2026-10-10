#!/usr/bin/env python3
"""Create/attach a local kit, preview by default. No remote operations or dependency installs."""
import argparse,json,os,shutil
from pathlib import Path
from kitlib import KIT_ROOT,load,no_symlink_ancestors,within,files

def plan(mode,target,source=KIT_ROOT):
    target=no_symlink_ancestors(target.expanduser());source=source.resolve()
    if (source/'PROTOCOL_ADAPTER.md').is_file():
        raise ValueError('This kit is the integrated Apple Protocol module (PROTOCOL_ADAPTER.md), not a standalone kit: '
                         'bootstrapping would copy it as if standalone and detach its canonical registries. In Apple Protocol '
                         'use the parent scripts/prepare_task.py; in the KiroCrew app use the Conductor and templates/TASK_HANDOFF.md.')
    for item in files(source):
        if item.is_symlink():raise ValueError("Canonical kit source must not contain symlinks")
    for skill in load(source/".agents/registry.json")["skills"]:
        within(source,skill["path"])
    if target.resolve()==source or target.resolve().is_relative_to(source):raise ValueError('Target cannot be the source or inside it')
    if mode not in {'new','attach'}:raise ValueError('Choose new or attach')
    if mode=='new':
        if target.exists() and (not target.is_dir() or any(target.iterdir())):raise ValueError('New target must be absent or empty')
        return {'mode':mode,'target':str(target),'kit_root':str(target),'copy_from':str(source),'actions':['Copy unified kit into empty directory; no git init/commit/remote writes']}
    if not target.is_dir():raise ValueError('Attach target must already exist')
    dest=target/'.apple-kit'
    if dest.exists():raise ValueError('Managed kit already exists; use a reviewed upgrade diff, not overwrite')
    no_symlink_ancestors(dest)
    skills=load(source/'.agents/registry.json')['skills']
    for s in skills:
        p=target/'.agents/skills'/s['name'];no_symlink_ancestors(p)
        if p.exists():raise ValueError('Existing skill conflict: '+s['name'])
    for rel in ['AGENTS.md','APPLE_KIT_BOOTSTRAP.md','.gitignore']:
        no_symlink_ancestors(target/rel)
    if (target/'APPLE_KIT_BOOTSTRAP.md').exists():raise ValueError('Existing bootstrap merge note; review it first')
    return {'mode':mode,'target':str(target),'kit_root':str(dest),'copy_from':str(source),'actions':['Copy kit into .apple-kit','Create repository-local canonical skill links','Preserve existing AGENTS.md; write required merge note if present','Append only .local ignore rule if needed'], 'existing_agents_requires_merge':(target/'AGENTS.md').exists()}

def apply_plan(p):
    target=Path(p['target']);source=Path(p['copy_from']);dest=Path(p['kit_root'])
    # Revalidate immediately before writes; never support a force flag.
    p=plan(p['mode'],target,source)
    ignore=shutil.ignore_patterns('.git','.local','.build','__pycache__','*.pyc','.DS_Store','.venv','node_modules','DerivedData')
    if p['mode']=='new':
        shutil.copytree(source,dest,dirs_exist_ok=target.exists(),ignore=ignore)
        return p
    shutil.copytree(source,dest,ignore=ignore)
    for s in load(source/'.agents/registry.json')['skills']:
        link=target/'.agents/skills'/s['name'];link.parent.mkdir(parents=True,exist_ok=True)
        link.symlink_to(os.path.relpath(dest/s['path'].rsplit('/',1)[0],link.parent),target_is_directory=True)
    text='# Apple kit repository adapter\n\nRead `.apple-kit/AGENTS.md` and its linked core/skill registry. KIT_ROOT is `.apple-kit`; REPO_ROOT is this repository. Existing repository instructions remain applicable. Stop on conflicts.\n'
    if (target/'AGENTS.md').exists():
        (target/'APPLE_KIT_BOOTSTRAP.md').write_text('# Owner-reviewed steering merge required\n\nPreserved existing AGENTS.md. Append or integrate this adapter after reviewing conflicts; until then root steering activation is incomplete.\n\n'+text,encoding='utf-8')
    else:(target/'AGENTS.md').write_text(text,encoding='utf-8')
    gi=target/'.gitignore';old=gi.read_text(encoding='utf-8') if gi.exists() else ''
    if '.local/' not in old.splitlines():gi.write_text(old.rstrip()+'\n\n# Apple kit local task/evidence data\n.local/\n',encoding='utf-8')
    return p
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['new','attach']);p.add_argument('--target',required=True,type=Path);p.add_argument('--apply',action='store_true');a=p.parse_args()
    try:
        result=plan(a.mode,a.target)
        if a.apply:result=apply_plan(result)
        result['applied']=a.apply;print(json.dumps(result,indent=2))
    except (ValueError,OSError) as e:p.exit(2,str(e)+'\n')
