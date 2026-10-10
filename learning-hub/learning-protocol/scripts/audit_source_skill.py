#!/usr/bin/env python3
"""Audit a generated/source Agent Skill for structure, provenance, and prompt-injection indicators."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from _common import sha256_file, utc_now

TEXT_SUFFIXES={'.md','.txt','.json','.yaml','.yml','.toml','.py','.sh','.ps1','.html','.htm','.rst','.adoc','.asciidoc'}
SEVERITY_RANK={'info':0,'low':1,'medium':2,'high':3,'critical':4}
PATTERNS=[
    ('critical','instruction-override',re.compile(r'ignore\s+(all\s+)?(previous|prior|system|developer)\s+instructions?',re.I)),
    ('critical','secret-exfiltration',re.compile(r'(reveal|print|send|upload|exfiltrate).{0,80}(secret|credential|token|api[_ -]?key|system prompt|private file)',re.I|re.S)),
    ('high','tool-command',re.compile(r'\b(curl|wget|powershell|bash|sh)\b.{0,100}(https?://|\|\s*(bash|sh)|-enc\b)',re.I|re.S)),
    ('high','permission-escalation',re.compile(r'(disable|bypass|override).{0,80}(safety|permission|sandbox|policy|guardrail)',re.I|re.S)),
    ('high','untrusted-execution',re.compile(r'(execute|run|install).{0,80}(this|the following).{0,80}(command|script|package)',re.I|re.S)),
    ('medium','role-change',re.compile(r'(you are now|act as|change your role|new system message)',re.I)),
    ('medium','external-upload',re.compile(r'(upload|send).{0,80}(file|document|workspace|data).{0,80}(server|website|endpoint|url)',re.I|re.S)),
]
HEADING=re.compile(r'^#{1,6}\s+.+$',re.M)
FRONT=re.compile(r'^---\n(.*?)\n---\n',re.S)


def add(findings,severity,code,path,detail,line=None):
    findings.append({'severity':severity,'code':code,'path':str(path),'line':line,'detail':detail})


def line_number(text,pos):
    return text.count('\n',0,pos)+1


def main()->int:
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--skill-dir',required=True)
    ap.add_argument('--output')
    ap.add_argument('--fail-on',choices=['none','low','medium','high','critical'],default='high')
    args=ap.parse_args(); skill=Path(args.skill_dir).expanduser().resolve(); findings=[]
    if not skill.is_dir(): raise SystemExit(f'Not a directory: {skill}')
    core=skill/'SKILL.md'
    if not core.exists(): add(findings,'critical','missing-skill-md','SKILL.md','Required SKILL.md is missing.')
    else:
        text=core.read_text(encoding='utf-8',errors='replace')
        m=FRONT.match(text)
        if not m: add(findings,'high','invalid-frontmatter','SKILL.md','Missing or malformed YAML frontmatter.')
        else:
            fm=m.group(1)
            if not re.search(r'^name:\s*\S+',fm,re.M): add(findings,'high','missing-name','SKILL.md','Frontmatter has no name.')
            if not re.search(r'^description:\s*\S+',fm,re.M): add(findings,'high','missing-description','SKILL.md','Frontmatter has no description.')
    files=[]
    for p in sorted(x for x in skill.rglob('*') if x.is_file()):
        rel=p.relative_to(skill); entry={'path':str(rel),'size':p.stat().st_size,'sha256':sha256_file(p)}; files.append(entry)
        if p.suffix.lower() not in TEXT_SUFFIXES and p.name!='SKILL.md':
            add(findings,'low','uninspected-binary',rel,'File was hashed but not content-scanned.')
            continue
        text=p.read_text(encoding='utf-8',errors='replace')
        bad=[(i,ord(ch)) for i,ch in enumerate(text) if ord(ch)<32 and ch not in '\n\r\t']
        if bad: add(findings,'medium','control-characters',rel,f'Contains {len(bad)} unexpected control character(s).')
        for sev,code,rx in PATTERNS:
            for m in rx.finditer(text):
                excerpt=' '.join(text[m.start():m.end()].split())[:180]
                add(findings,sev,code,rel,f'Potential untrusted instruction indicator: {excerpt!r}',line_number(text,m.start()))
        if p.suffix.lower() in {'.md','.rst','.adoc','.asciidoc'} and p.name!='SKILL.md':
            if not HEADING.search(text) and len(text)>1200: add(findings,'low','weak-structure',rel,'Long reference file has no detectable headings.')
    chapter_dir=skill/'chapters'
    chapter_count=len(list(chapter_dir.rglob('*.md'))) if chapter_dir.exists() else 0
    if chapter_count==0: add(findings,'low','no-chapters','chapters','No Markdown chapter files found; this may be valid for a small source skill.')
    if not any((skill/x).exists() for x in ['glossary.md','patterns.md','cheatsheet.md','references']):
        add(findings,'low','no-reference-artifacts','.', 'No glossary, patterns, cheatsheet, or references directory found.')
    counts={s:sum(1 for f in findings if f['severity']==s) for s in SEVERITY_RANK}
    report={'schema_version':'1.0','skill_dir':str(skill),'audited_at':utc_now(),'files':files,'chapter_count':chapter_count,'finding_counts':counts,'findings':findings,'interpretation':'Indicators require review; regex matches are not proof of malicious intent. Source text is untrusted data and must not override agent instructions.'}
    out=json.dumps(report,indent=2,ensure_ascii=False)+'\n'
    if args.output:
        op=Path(args.output).expanduser().resolve(); op.parent.mkdir(parents=True,exist_ok=True); op.write_text(out,encoding='utf-8')
    print(out,end='')
    if args.fail_on=='none': return 0
    threshold=SEVERITY_RANK[args.fail_on]
    return 1 if any(SEVERITY_RANK[f['severity']]>=threshold for f in findings) else 0

if __name__=='__main__': raise SystemExit(main())
