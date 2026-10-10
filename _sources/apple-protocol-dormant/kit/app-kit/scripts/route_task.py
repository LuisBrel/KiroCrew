#!/usr/bin/env python3
"""Suggest relevant skills. Keyword/path hints are not a substitute for scope review."""
import argparse,fnmatch,json,re
from kitlib import KIT_ROOT,load

def route(text,paths=(),root=KIT_ROOT):
    registry=load(root/'.agents/registry.json')['skills']
    tokens=set(re.findall(r'[a-z0-9]+',text.lower()))
    scores=[]
    for s in registry:
        score=len(tokens & set(s['triggers']))
        if any(fnmatch.fnmatch(p,pat) for p in paths for pat in s['path_patterns']):score+=4
        if s['name'] in text.lower():score+=8
        if score:scores.append((score,s))
    scores.sort(key=lambda x:(-x[0],x[1]['name']))
    primary=scores[0][1]['name'] if scores else 'agent-orchestration'
    selected=[s['name'] for _,s in scores[:4]] or [primary]
    routing=load(root/'.agents/routes.json')
    for name in routing.get('always_consider',[]):
        if name not in selected:selected.append(name)
    safety=routing['safety_routes']
    for name,terms in safety.items():
        if any(term in text.lower() for term in terms) and name not in selected:selected.append(name)
    by_name={s['name']:s for s in registry}
    cursor=0
    while cursor<len(selected):
        name=selected[cursor];cursor+=1
        if name not in by_name:raise ValueError('Unknown routed skill: '+name)
        for companion in by_name[name].get('companion_skills',[]):
            if companion not in selected:selected.append(companion)
    chosen=[by_name[name] for name in selected]
    return {'primary':primary,'skills':[{k:s[k] for k in ['name','path','workflow','gate_ids','source_ids','activation']} for s in chosen],
            'warning':'Hints only. Read core steering, inspect scope and confirm conditional-feature activation.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('task');p.add_argument('--paths',nargs='*',default=[])
    a=p.parse_args();print(json.dumps(route(a.task,a.paths),indent=2))
