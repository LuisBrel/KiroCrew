#!/usr/bin/env python3
"""Generate non-authoritative human-readable views from canonical registries."""
from pathlib import Path
import json,re
from kitlib import KIT_ROOT,load,within,no_symlink_ancestors
BEGIN='<!-- GENERATED COVERAGE: DO NOT EDIT -->'
END='<!-- END GENERATED COVERAGE -->'
def views(root=KIT_ROOT):
    registry=load(root/'.agents/registry.json')['skills']
    gates=load(root/'compliance/release-gates.json')['gates']
    sources=load(root/'research/sources.json')['sources'];sm={s['id']:s for s in sources}
    out={}
    stext=['# Source register','', 'Generated from `sources.json`. Per-source verification/origin governs; a link is not proof of review.','']
    for s in sources:
        stext += [f"## {s['id']} — {s['title']}",f"[Official/source page]({s['url']})",f"Verification: {s['verification']}; origin: {s.get('review_origin','unknown')}; semantic review: {s.get('last_semantic_review') or 'UNRESOLVED'}; review interval: {s.get('review_interval_days')} days.",s.get('note',''),'']
    out['research/SOURCES.md']='\n'.join(stext).rstrip()+'\n'
    lines=['# Skill map','', 'Generated from `.agents/registry.json`. Canonical skill paths are relative to KIT_ROOT.','', '| Skill | Purpose | Activation | Workflow |','|---|---|---|---|']
    for s in registry:
        lines.append(f"| [{s['name']}](../../{s['path']}) | {s['description']} | {s['activation']} | [{Path(s['workflow']).stem}](../../{s['workflow']}) |")
        p=within(root,s['path']);txt=p.read_text(encoding='utf-8')
        block=[BEGIN,'## Linked requirements and official update links','', 'This block is generated. Read full acceptance/evidence fields in [the gate registry](../../compliance/release-gates.json).']
        gs=[g for g in gates if g['id'] in s['gate_ids']]
        if gs:
            block += ['','| Gate | Requirement | Basis |','|---|---|---|']
            for g in gs:block.append(f"| {g['id']} | {g['requirement']} | {g['requirement_type']} |")
        else:block+=['No exclusively owned release gate; map the task to product acceptance and supporting gates.']
        block+=['','### Source links to recheck','']
        for sid in s['source_ids']:
            x=sm[sid];block.append(f"- [{sid} — {x['title']}]({x['url']})")
        block+=['','Follow [update protocol](../../research/UPDATE_PROTOCOL.md); a fetched page does not automatically refresh semantic review.',END]
        b='\n'.join(block)
        if (BEGIN in txt or END in txt) and (txt.count(BEGIN)!=1 or txt.count(END)!=1 or txt.index(BEGIN)>txt.index(END)):
            raise ValueError('Malformed generated block (one BEGIN before one END required): '+s['path'])
        txt=re.sub(re.escape(BEGIN)+r'.*?'+re.escape(END),lambda _:b,txt,flags=re.S) if BEGIN in txt else txt.rstrip()+'\n\n'+b+'\n'
        out[s['path']]=txt
    out['docs/steering/SKILLS_MAP.md']='\n'.join(lines)+'\n'
    lines=['# Requirement-to-skill coverage','', 'Generated from the canonical gate registry. Coverage means documented ownership, NOT implementation or legal certification.','', '| ID | Requirement | Basis | Primary skill | Sources | Applies to V1 |','|---|---|---|---|---|---|']
    for g in gates:lines.append(f"| {g['id']} | {g['requirement']} | {g['requirement_type']} | {g['primary_skill']} | {', '.join(g['source_ids'])} | {g['applies_to_v1']} |")
    out['docs/steering/REQUIREMENTS_MAP.md']='\n'.join(lines)+'\n'
    groups=load(root/'compliance/user-requirements.json')['groups']
    out['docs/steering/SEVEN_REQUIREMENTS.md']='# The seven requested Apple requirements\n\nThis is a generated index, not a second rulebook. Every item is linked to implementation/review ownership.\n\n'+'\n\n'.join(f"## {g['name']}\nPrimary skill: `{g['primary_skill']}`. Gates: {', '.join(g['gate_ids'])}.\n\n"+' · '.join(f"[{sid}]({sm[sid]['url']})" for sid in g['source_ids']) for g in groups)+'\n'
    return out
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');a=p.parse_args()
    pending=[]
    for rel,text in views().items():
        path=within(KIT_ROOT,rel,must_exist=False)
        if not path.exists() or path.read_text(encoding='utf-8')!=text:pending.append(rel)
        # Bytes, so a Windows run writes LF (SHA256SUMS pins LF), and only files that changed.
        if not a.check and rel in pending:no_symlink_ancestors(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(text.encode('utf-8'))
    print(json.dumps({'mode':'check' if a.check else 'generate','changed_or_stale':pending},indent=2))
    raise SystemExit(1 if a.check and pending else 0)
