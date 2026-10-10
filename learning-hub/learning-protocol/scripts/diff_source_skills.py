#!/usr/bin/env python3
"""Compare two generated/source Agent Skill directories by hashes and Markdown headings."""
from __future__ import annotations
import argparse,json,re
from pathlib import Path
from _common import sha256_file,utc_now

TEXT_SUFFIXES={'.md','.txt','.json','.yaml','.yml','.toml','.py','.sh','.ps1','.rst','.adoc','.asciidoc'}
HEADING=re.compile(r'^(#{1,6})\s+(.+?)\s*$',re.M)

def inventory(root:Path):
    data={}
    for p in sorted(x for x in root.rglob('*') if x.is_file()):
        rel=str(p.relative_to(root)); rec={'sha256':sha256_file(p),'size':p.stat().st_size,'headings':[]}
        if p.suffix.lower() in TEXT_SUFFIXES or p.name=='SKILL.md':
            text=p.read_text(encoding='utf-8',errors='replace'); rec['headings']=[{'level':len(m.group(1)),'title':m.group(2).strip()} for m in HEADING.finditer(text)]
        data[rel]=rec
    return data

def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--old',required=True); ap.add_argument('--new',required=True); ap.add_argument('--output'); args=ap.parse_args()
    old=Path(args.old).expanduser().resolve(); new=Path(args.new).expanduser().resolve()
    if not old.is_dir() or not new.is_dir(): raise SystemExit('Both --old and --new must be directories.')
    a=inventory(old); b=inventory(new); ak=set(a); bk=set(b)
    added=sorted(bk-ak); removed=sorted(ak-bk); changed=sorted(k for k in ak&bk if a[k]['sha256']!=b[k]['sha256']); unchanged=sorted(k for k in ak&bk if a[k]['sha256']==b[k]['sha256'])
    heading_changes=[]
    for k in changed:
        ah=[x['title'] for x in a[k]['headings']]; bh=[x['title'] for x in b[k]['headings']]
        if ah!=bh: heading_changes.append({'path':k,'added':sorted(set(bh)-set(ah)),'removed':sorted(set(ah)-set(bh)),'old_order':ah,'new_order':bh})
    report={'schema_version':'1.0','compared_at':utc_now(),'old':str(old),'new':str(new),'summary':{'added':len(added),'removed':len(removed),'changed':len(changed),'unchanged':len(unchanged)},'added':added,'removed':removed,'changed':changed,'heading_changes':heading_changes,'migration_note':'Review changed/removed locators. Preserve stable topic IDs where meaning is unchanged; mark affected topics review_required rather than deleting evidence.'}
    out=json.dumps(report,indent=2,ensure_ascii=False)+'\n'
    if args.output:
        p=Path(args.output).expanduser().resolve(); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(out,encoding='utf-8')
    print(out,end=''); return 0
if __name__=='__main__': raise SystemExit(main())
