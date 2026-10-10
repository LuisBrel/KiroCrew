"""Prepare or inspect a claim ledger. Default operations never fetch or edit sources.

init --apply is an explicit course-contract write; all other commands are read-only
except a requested --output report. A partial ledger is never auto-promoted.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.claim_evidence import audit, field_inventory, new_ledger, research_queue, stable_hash


def atomic_write(path: Path, data) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,temp=tempfile.mkstemp(prefix='claim-ledger-',suffix='.json',dir=path.parent)
    try:
        # newline='\n': text mode wrote CRLF on Windows, rewriting a whole LF contract.
        with os.fdopen(fd,'w',encoding='utf-8',newline='\n') as f:
            json.dump(data,f,indent=2,ensure_ascii=False);f.write('\n')
        os.replace(temp,path)
    finally:
        if os.path.exists(temp):os.unlink(temp)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['init','audit','inventory','research-queue','priorities'])
    parser.add_argument('contract',type=Path);parser.add_argument('--output',type=Path)
    parser.add_argument('--mode',choices=['source_only','verified_expansion'],default='source_only')
    parser.add_argument('--authorization',default='');parser.add_argument('--apply',action='store_true')
    parser.add_argument('--require-reviewed',action='store_true')
    args=parser.parse_args()
    package=json.loads(args.contract.read_text(encoding='utf-8'))
    if args.apply and args.action!='init':parser.error('--apply is only for init')
    if args.output and args.output.resolve()==args.contract.resolve():parser.error('A report must not overwrite the course contract')
    if args.action=='init':
        if 'grounding' in package:parser.error('An evidence ledger already exists; do not overwrite its reviews')
        if args.mode=='verified_expansion' and not args.authorization.strip():parser.error('Record the explicit permission for outside research')
        package['grounding']=new_ledger(package,mode=args.mode,authorization=args.authorization)
        if args.apply:atomic_write(args.contract,package)
        result={'applied':args.apply,'grounding':package['grounding']}
    elif args.action=='inventory':
        result={'fields':[{'pointer':p,'sha256':stable_hash(value),'characters':len(value)}
                           for p,value in field_inventory(package).items()],
            'note':'This is a text-field inventory, not an automated count of factual claims.'}
    elif args.action=='priorities':
        from tools.review_priorities import priority_targets
        result=priority_targets(package,report=audit(package,root=args.contract.parent))
    else:
        result=audit(package,root=args.contract.parent)
        if args.action=='research-queue':result=research_queue(package,result)
    if args.output:atomic_write(args.output,result)
    print(json.dumps(result,indent=2,ensure_ascii=False))
    if args.action=='audit':
        return 0 if result['valid'] and (not args.require_reviewed or result['publication_ready']) else 1
    return 0


if __name__=='__main__':raise SystemExit(main())
