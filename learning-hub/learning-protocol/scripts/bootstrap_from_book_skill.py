#!/usr/bin/env python3
"""Create a draft curriculum/roadmap/state skeleton from a generated book-to-skill skill."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from _common import atomic_write_json, load_json, require_workspace, sha256_file, slugify, utc_now

HEADING_RE=re.compile(r'^(#{1,6})\s+(.+?)\s*$',re.M)


def first_title(text: str, fallback: str) -> str:
    for _, title in HEADING_RE.findall(text):
        if title.strip().lower() not in {'overview','contents','table of contents'}: return re.sub(r'[`*_]','',title).strip()
    return fallback


def headings(text: str) -> list[str]:
    seen=[]
    for _, title in HEADING_RE.findall(text):
        title=re.sub(r'[`*_]','',title).strip()
        if title and title.lower() not in {'overview','summary','references','further reading'} and title not in seen: seen.append(title)
    return seen


def main() -> int:
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--skill-dir',required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--course-id',required=True); ap.add_argument('--title'); ap.add_argument('--force',action='store_true')
    args=ap.parse_args(); skill_dir=Path(args.skill_dir).expanduser().resolve(); ws=require_workspace(args.workspace)
    if not (skill_dir/'SKILL.md').exists(): raise SystemExit(f'No SKILL.md found in {skill_dir}')
    course_id=slugify(args.course_id); now=utc_now(); core=(skill_dir/'SKILL.md').read_text(encoding='utf-8',errors='replace'); title=args.title or first_title(core,course_id.replace('-',' ').title())
    chapter_files=sorted((skill_dir/'chapters').rglob('*.md')) if (skill_dir/'chapters').exists() else []
    if not chapter_files:
        chapter_files=[p for p in [skill_dir/'patterns.md',skill_dir/'glossary.md',skill_dir/'cheatsheet.md'] if p.exists()]
    if not chapter_files: raise SystemExit('No chapter/reference Markdown files found; inspect the generated source skill before bootstrapping.')

    sources=[]
    for p in [skill_dir/'SKILL.md',*chapter_files,*[x for x in [skill_dir/'glossary.md',skill_dir/'patterns.md',skill_dir/'cheatsheet.md'] if x.exists() and x not in chapter_files]]:
        sources.append({'path':str(p),'relative_path':str(p.relative_to(skill_dir)),'sha256':sha256_file(p),'title':first_title(p.read_text(encoding='utf-8',errors='replace'),p.stem)})
    source_id=f'src-{course_id}-book-skill'
    manifest={'schema_version':'1.0','sources':[{'id':source_id,'title':title,'author_or_owner':'See generated source skill metadata','authority':'educational','version':'generated-skill-draft','published_or_updated':None,'path_or_url':str(skill_dir),'sha256':sha256_file(skill_dir/'SKILL.md'),'format':'Agent Skill / Markdown','rights_note':'Source documents retain their original rights.','ingestion_status':'needs-review','security_findings':[],'notes':'Bootstrapped from a book-to-skill output; authority and provenance require agent review.','files':sources}],'conflicts':[],'updated_at':now}

    units=[]; topics=[]; sequence=[]; previous_topic=None
    for i,p in enumerate(chapter_files,1):
        text=p.read_text(encoding='utf-8',errors='replace'); unit_title=first_title(text,p.stem.replace('-',' ').title()); unit_id=f'{course_id}.u{i:02d}'; unit_topic_ids=[]
        hs=headings(text)
        candidates=[h for h in hs if h != unit_title][:12] or [unit_title]
        used=set()
        for j,h in enumerate(candidates,1):
            base=slugify(h); topic_id=f'{course_id}.{base}'
            if topic_id in used or any(t['id']==topic_id for t in topics): topic_id=f'{topic_id}-{i:02d}-{j:02d}'
            used.add(topic_id); prereqs=[]
            if previous_topic: prereqs=[{'topic_id':previous_topic,'edge_type':'conceptual','confidence':'draft','reason':'Sequential bootstrap only; Curriculum Architect must verify.','source_locator':None}]
            topic={'id':topic_id,'title':h,'unit_id':unit_id,'required':True,'status_note':'Auto-generated draft; verify scope, granularity, and prerequisite order.','outcomes':[{'id':f'{topic_id}.o1','behavior':f'Explain the core idea of {h} accurately using the source.','evidence_stage':'explanation'},{'id':f'{topic_id}.o2','behavior':f'Apply or use {h} in a fresh task appropriate to the source domain.','evidence_stage':'transfer'}],'prerequisites':prereqs,'source_locators':[{'source_id':source_id,'path':str(p.relative_to(skill_dir)),'heading':h}],'teaching_adapter':'universal-mastery-tutor','estimated_minutes':{'optimistic':30,'expected':60,'conservative':120,'confidence':'draft'},'misconception_tags':[],'mastery_gate_id':f'gate-{topic_id}'}
            topics.append(topic); unit_topic_ids.append(topic_id); sequence.append(topic_id); previous_topic=topic_id
        units.append({'id':unit_id,'title':unit_title,'topic_ids':unit_topic_ids,'source_locators':[{'source_id':source_id,'path':str(p.relative_to(skill_dir))}]})

    curriculum={'schema_version':'1.0','curriculum_id':course_id,'title':title,'version':'0.1-bootstrap-draft','source_ids':[source_id],'scope_notes':'Generated deterministically from source-skill headings. Requires source-to-mastery and domain review before teaching.','units':units,'topics':topics,'conflicts':[],'updated_at':now}
    milestones=[]
    for i,u in enumerate(units,1):
        n=len(u['topic_ids']); milestones.append({'id':f'{course_id}.m{i:02d}','title':u['title'],'topic_ids':u['topic_ids'],'exit_evidence':['Independent execution/production on required outcomes','Changed-context transfer task','Delayed retrieval scheduled'],'effort_hours':{'optimistic':round(n*0.5,1),'expected':round(n*1.0,1),'conservative':round(n*2.0,1)},'target_date':None,'status':'draft'})
    roadmap={'schema_version':'1.0','roadmap_id':f'{course_id}-default','curriculum_id':course_id,'version':'0.1-bootstrap-draft','learner_id':load_json(ws/'profile/learner-profile.json').get('learner_id','default'),'goal_ids':[],'active_topic_id':sequence[0] if sequence else None,'sequence':sequence,'milestones':milestones,'assumptions':['Document headings approximate teachable concepts.','Sequential prerequisites are placeholders, not verified.','Effort ranges are bootstrap estimates only.'],'risks':[{'id':'bootstrap-prerequisites','severity':'high','description':'Prerequisites were inferred from order and require domain review.'},{'id':'bootstrap-coverage','severity':'medium','description':'Heading extraction may miss implicit concepts, examples, figures, or procedures.'}],'recalibration':{'after_sessions':2,'after_milestones':1},'updated_at':now}

    outputs=[ws/'sources'/course_id/'manifest.json',ws/'curricula'/f'{course_id}.curriculum.json',ws/'roadmaps'/f'{course_id}.roadmap.json']
    if not args.force and any(p.exists() for p in outputs): raise SystemExit('One or more output files already exist. Use --force after backing up/reviewing.')
    for p,data in zip(outputs,[manifest,curriculum,roadmap]): atomic_write_json(p,data,backup=args.force)

    progress_path=ws/'progress/progress.json'; progress=load_json(progress_path)
    for tid in sequence:
        progress.setdefault('topics',{}).setdefault(tid,{'status':'not-started','highest_evidence_stage':'none','evidence_ids':[],'confidence':None,'last_practiced_at':None,'next_review_at':None,'review_required':False,'active_misconception_ids':[],'notes':'Initialized from source-skill bootstrap draft.'})
    progress['active_track_id']=course_id; progress['exact_next_action']=f'Run source-to-mastery review for {course_id}; do not begin teaching until prerequisite and coverage audit passes.'; progress['updated_at']=now; atomic_write_json(progress_path,progress)

    md=['# Roadmap Draft — '+title,'','> Bootstrap output. Curriculum Architect and Quality Auditor review required.','',f'- Source skill: `{skill_dir}`',f'- Units: {len(units)}',f'- Draft topics: {len(topics)}','','## Milestones']
    for m in milestones: md += [f"### {m['title']}",f"- Topics: {len(m['topic_ids'])}",f"- Effort range: {m['effort_hours']['optimistic']}–{m['effort_hours']['conservative']} h (expected {m['effort_hours']['expected']} h)",f"- Exit: {'; '.join(m['exit_evidence'])}",'']
    md += ['## Required next audit','','1. Inspect figures/tables and implicit concepts not represented by headings.','2. Verify every prerequisite edge and add outside-source foundations.','3. Replace generic outcomes with domain-observable behaviors.','4. Select domain teaching adapters.','5. Build diagnostic and mastery blueprints.','6. Resolve high findings before teaching.','']
    (ws/'roadmaps'/f'{course_id}.md').write_text('\n'.join(md),encoding='utf-8')
    print(json.dumps({'course_id':course_id,'title':title,'units':len(units),'topics':len(topics),'outputs':[str(p) for p in outputs]},indent=2))
    return 0

if __name__=='__main__': raise SystemExit(main())
