"""Remove only unchanged, manifest-listed PNGs from superseded render caches.

Retains the current and one previous snapshot per course, PDFs, reports, releases,
source originals, personal copies and worktree-preservation archives. Dry-run by
default. No Git operations, source deletion, or history rewriting.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def plan(output):
    output=Path(output).resolve();candidates=[];protected=[];warnings=[];bindings={}
    for course in sorted(output.iterdir()):
        assets=course/'assets';latest=assets/'latest-render.json';base=assets/'render'
        if course.is_symlink() or assets.is_symlink() or base.is_symlink() or not latest.is_file():continue
        if latest.is_symlink():continue
        mark=json.loads(latest.read_text());current=(course/mark['relative_directory']).resolve()
        if current.parent!=base.resolve() or not current.is_dir():
            warnings.append('Unresolved current renderer: '+course.name);continue
        snapshots=[]
        for folder in base.iterdir():
            report=folder/'render-report.json'
            if folder.is_symlink() or not re.fullmatch(r'[a-f0-9]{32}',folder.name) or not report.is_file() or report.is_symlink():continue
            r=json.loads(report.read_text())
            if r.get('schema_version')!=2 or r.get('course')!=course.name or r.get('cache_key')!=folder.name:continue
            if not r.get('document_structure',{}).get('pass'):continue
            snapshots.append((folder,report,r))
        previous=sorted((s for s in snapshots if s[0].resolve()!=current),key=lambda s:s[1].stat().st_mtime,reverse=True)[:1]
        keep={current,*[s[0].resolve() for s in previous]}
        receipt=assets/'visual_review.json'
        if receipt.is_file() and not receipt.is_symlink():
            reviewed=json.loads(receipt.read_text())
            keep.update(f.resolve() for f,_,r in snapshots if r.get('docx_sha256')==reviewed.get('docx_sha256'))
        protected.extend(str(f.relative_to(output)) for f in keep)
        bindings[str(latest.relative_to(output))]=digest(latest)
        for folder,report,r in snapshots:
            if folder.resolve() in keep:continue
            bindings[str(report.relative_to(output))]=digest(report)
            for name,expected in r.get('page_sha256',{}).items():
                if not re.fullmatch(r'page-\d{4,6}\.png',name) or name not in r.get('page_images',[]):continue
                path=folder/name
                if not path.is_file() or path.is_symlink():continue
                if digest(path)!=expected:warnings.append('Modified image retained: '+str(path.relative_to(output)));continue
                candidates.append({'path':str(path.relative_to(output)),'sha256':expected,'bytes':path.stat().st_size})
    return {'candidates':candidates,'protected_snapshots':protected,'bindings':bindings,'warnings':warnings,
        'reclaimable_bytes':sum(x['bytes'] for x in candidates),'files':len(candidates)}


def apply(output,record):
    output=Path(output).resolve()
    def resolve(name):
        path=output/name
        if path.is_symlink() or output not in path.resolve().parents:raise ValueError('Unsafe cache path')
        return path
    for name,expected in record['bindings'].items():
        if digest(resolve(name))!=expected:raise ValueError('Current render or manifest changed; replan')
    for item in record['candidates']:
        path=resolve(item['path'])
        if path.parent.parent.name!='render' or not re.fullmatch(r'page-\d{4,6}\.png',path.name):raise ValueError('Only generated page images can be pruned')
        if str(path.parent.relative_to(output)) in record['protected_snapshots']:raise ValueError('Current/retained snapshot is protected')
        if not path.is_file() or path.stat().st_size!=item['bytes'] or digest(path)!=item['sha256']:raise ValueError('Candidate changed; no removal started')
    removed=0
    for item in record['candidates']:
        resolve(item['path']).unlink();removed+=item['bytes']
    return {'removed_files':len(record['candidates']),'reclaimed_bytes':removed,
        'originals_releases_personal_files_untouched':True,'history_rewritten':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    output=ROOT/'output';record=plan(output)
    if args.apply:record['result']=apply(output,record)
    record['applied']=args.apply
    target=output/'_cleanup'/('render-cache-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({k:v for k,v in record.items() if k not in {'candidates','bindings','protected_snapshots'}},indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
