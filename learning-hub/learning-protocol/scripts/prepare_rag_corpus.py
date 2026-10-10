#!/usr/bin/env python3
"""Prepare heading-aware NDJSON chunks for a model-agnostic RAG/embedding pipeline."""
from __future__ import annotations

import argparse
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from _common import sha256_file, slugify, utc_now

SUPPORTED={'.md','.markdown','.txt','.rst','.adoc','.asciidoc','.html','.htm','.py','.json','.yaml','.yml','.toml'}
HEADING=re.compile(r'^(#{1,6})\s+(.+?)\s*$',re.M)

class TextExtractor(HTMLParser):
    def __init__(self): super().__init__(); self.parts=[]
    def handle_data(self,data): self.parts.append(data)


def read_text(path: Path) -> str:
    text=path.read_text(encoding='utf-8',errors='replace')
    if path.suffix.lower() in {'.html','.htm'}:
        p=TextExtractor(); p.feed(text); text='\n'.join(p.parts)
    return text.replace('\r\n','\n')


def sections(text: str, fallback: str):
    matches=list(HEADING.finditer(text))
    if not matches: return [(fallback,text)]
    out=[]
    if text[:matches[0].start()].strip(): out.append((fallback,text[:matches[0].start()]))
    stack=[]
    for i,m in enumerate(matches):
        level=len(m.group(1)); title=m.group(2).strip(); stack=stack[:level-1]+[title]; start=m.end(); end=matches[i+1].start() if i+1<len(matches) else len(text); out.append((' > '.join(stack),text[start:end]))
    return out


def split_chunks(text: str,max_chars: int,overlap: int):
    paras=[p.strip() for p in re.split(r'\n\s*\n',text) if p.strip()]
    chunks=[]; current=''
    for para in paras:
        if len(para)>max_chars:
            if current: chunks.append(current); current=''
            pos=0
            while pos<len(para):
                end=min(len(para),pos+max_chars); chunks.append(para[pos:end]); pos=max(end-overlap,pos+1)
        elif not current: current=para
        elif len(current)+2+len(para)<=max_chars: current += '\n\n'+para
        else: chunks.append(current); tail=current[-overlap:] if overlap else ''; current=(tail+'\n\n'+para).strip()
    if current: chunks.append(current)
    return chunks


def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--input',action='append',required=True,help='Input file or directory; repeatable'); ap.add_argument('--output',required=True); ap.add_argument('--index',required=True); ap.add_argument('--max-chars',type=int,default=3500); ap.add_argument('--overlap',type=int,default=250); ap.add_argument('--authority',default='educational'); ap.add_argument('--source-id-prefix',default='rag')
    args=ap.parse_args(); paths=[]
    for value in args.input:
        p=Path(value).expanduser().resolve()
        if p.is_dir(): paths.extend(x for x in p.rglob('*') if x.is_file() and x.suffix.lower() in SUPPORTED)
        elif p.is_file() and p.suffix.lower() in SUPPORTED: paths.append(p)
        else: raise SystemExit(f'Unsupported or missing input: {p}')
    paths=sorted(set(paths)); output=Path(args.output).expanduser().resolve(); output.parent.mkdir(parents=True,exist_ok=True); count=0
    with output.open('w',encoding='utf-8') as fh:
        for path in paths:
            text=read_text(path); source_hash=sha256_file(path); source_id=f'{slugify(args.source_id_prefix)}-{source_hash[:12]}'
            for heading,body in sections(text,path.stem):
                for n,chunk in enumerate(split_chunks(body,args.max_chars,args.overlap),1):
                    if not chunk.strip(): continue
                    rid=f'{source_id}-{slugify(heading)[:48]}-{n:03d}'; rec={'id':rid,'index':args.index,'text':chunk,'title':path.stem,'heading':heading,'source_path':str(path),'source_id':source_id,'locator':heading,'authority':args.authority,'source_sha256':source_hash,'created_at':utc_now(),'tags':[]}
                    fh.write(json.dumps(rec,ensure_ascii=False)+'\n'); count+=1
    print(json.dumps({'output':str(output),'files':len(paths),'chunks':count,'index':args.index},indent=2)); return 0

if __name__=='__main__': raise SystemExit(main())
