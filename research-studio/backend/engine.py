"""Domain controller. Models propose; transactions enforce state and authority."""
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timedelta, timezone
import copy
import json
import uuid
from urllib.parse import urlsplit
from .common import StudioError, choice, digest, dumps, fields, integer, now, project_phase, require, safe_id, text
from .store import Store, Tx

ROOT=Path(__file__).resolve().parent.parent
CURRICULUM=json.loads((ROOT/'curriculum/core.json').read_text(encoding='utf-8'))
METHODS=json.loads((ROOT/'method-packs/index.json').read_text(encoding='utf-8'))
STEPS=CURRICULUM['steps']
from .admission import ACTIVE, admit, require_quiescent
BASELINE_PROMPT='Decide whether the supplied source evidence supports the exact claim. Use supported, contradicted, or insufficient. Give a concise reason and identify the relevant evidence. Metadata alone is insufficient.'
BASELINE_HASH=digest(BASELINE_PROMPT)


def execution_fingerprint(kind: str) -> str:
    """Refuse replay across a changed executor/agent/template, including app upgrades."""
    paths = ['workflows/one_step.py'] + [str(p.relative_to(ROOT)) for p in sorted((ROOT/'backend').glob('*.py'))]
    if kind in ('sampling','campaign'):paths += ['tools/sampling_worker.py']
    if kind in ('iris','campaign'):paths += ['tools/iris_worker.py','examples/iris-study/data/iris.csv','examples/iris-study/data/provenance.json']
    if kind in ('research','campaign','feedback','triage','evaluate','improve','write'):
        paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'agents').glob('*.json'))]
    if kind=='feedback':paths += ['curriculum/core.json','curriculum/modules.json']
    return digest({path: digest((ROOT/path).read_text(encoding='utf-8')) for path in paths})



def has_active(tx: Tx) -> bool: return any(r.get('status') in ACTIVE for r in tx.list('job'))
def invalidate(p: dict, phase: int) -> None:
    # The project body is owner-editable, so read the two fields defensively.
    p['gates']={k:v for k,v in (p.get('gates') or {}).items() if int(k)<phase}
    p['phase']=min(project_phase(p),phase)

def owned(tx: Tx, ids: list, kinds: tuple[str,...]) -> list[dict]:
    require(isinstance(ids,list) and len(ids)<=100,'invalid_references','References must be a bounded list.')
    result=[]
    for rid in ids:
        r=tx.get(safe_id(rid));require(r['kind'] in kinds,'invalid_reference','Reference has the wrong record type.');result.append(r)
    return result

def check_url(url: str) -> str:
    url=text(url,'URL',2048);p=urlsplit(url)
    require(p.scheme in ('https','http') and p.hostname is not None and not p.username and not p.password,'invalid_url','Provide an HTTP(S) source URL without credentials.')
    return url

def current_attempt(tx: Tx,phase: int) -> dict | None:
    return next((r for r in reversed(tx.list('attempt')) if r.get('phase')==phase),None)

def artifacts_for_phase(tx: Tx,phase: int) -> None:
    if phase==1:require(any(r.get('access')!='metadata' and r.get('passage') and r.get('location') for r in tx.list('source')),'missing_evidence','Record a source passage and its location; metadata alone is not an inspection.',409)
    if phase==3:require(bool(tx.list('protocol')),'missing_protocol','Save a method protocol first.',409)
    if phase==5:
        if tx.project().get('method') in ('computational','replication'):
            require(any(r.get('status')=='completed' for r in tx.list('run')),'missing_run','Complete an actual experiment first.',409)
        else:
            require(bool(tx.list('investigation')),'missing_investigation','Save a proof, screening or interpretive investigation record appropriate to this method.',409)
    if phase==7:require(bool(tx.list('claim')),'missing_claim','Save a claim linked to evidence first.',409)
    if phase==8:require(bool(tx.list('manuscript')),'missing_manuscript','Save a manuscript section first.',409)
    if phase==10:require(bool(tx.list('venue')),'missing_venue','Save a venue/policy checklist first.',409)

class Engine:
    def __init__(self,store: Store):self.store=store
    def command(self,pid: str,action: str,data: dict,*,expected: int,key: str,actor: str='operator') -> dict:
        require(actor=='operator','human_required','This operation requires an authenticated human dashboard action.',403)
        require(action in COMMANDS,'unknown_command','Unknown command.')
        safe_id(key);integer(expected,'revision',0,10**9)
        def apply(tx):
            require(not tx.project().get('archived_at') or action=='project.restore','project_archived','Restore this archived project before changing it.',409)
            return COMMANDS[action](tx,data)
        return self.store.mutate(pid,action,data,apply,expected=expected,key=key,actor=actor)


def set_project(tx: Tx,d: dict):
    fields(d,{'title','question','mode','method'})
    require_quiescent(tx)
    p=tx.project()
    for k,v in d.items():
        if k=='title':p[k]=text(v,k,120)
        elif k=='question':
            v=text(v,k,4000)
            if v!=p[k]:p[k]=v;p['scope_revision']=p.get('scope_revision',0)+1;invalidate(p,0)
        elif k=='mode':p[k]=choice(v,k,['guided','assisted','autonomous'])
        else:
            choice(v,k,list(METHODS))
            if v!=p[k]:p[k]=v;p['scope_revision']=p.get('scope_revision',0)+1;invalidate(p,0)
    tx.set_project(p);return p

def save_attempt(tx: Tx,d: dict):
    fields(d,{'phase','content'},{'phase','content'});p=tx.project();phase=integer(d['phase'],'phase',0,11)
    require(p.get('mode')!='autonomous','mode_mismatch','Switch to a learning mode before submitting an attempt.',409)
    require(phase<=project_phase(p),'locked_phase','Complete earlier steps first.',409)
    content=text(d['content'],'attempt',20000,5)
    old=current_attempt(tx,phase)
    if old and old['content']==content and old.get('scope_revision')==p['scope_revision']:return old
    assistance=[r['id'] for r in tx.list('assistance') if r['phase']==phase]
    row=tx.record('attempt',{'phase':phase,'content':content,'content_hash':digest(content),'assistance_ids':assistance,'scope_revision':p.get('scope_revision')})
    invalidate(p,phase);tx.set_project(p);return row

def assistance(tx: Tx,d: dict):
    fields(d,{'phase','kind'},{'phase','kind'});p=tx.project();phase=integer(d['phase'],'phase',0,11)
    require(phase<=project_phase(p),'locked_phase','This step is not open yet.',409)
    kind=choice(d['kind'],'assistance',['lesson','hint','example','mentor'])
    return tx.record('assistance',{'phase':phase,'assistance_type':kind})

def structural_feedback(tx: Tx,d: dict):
    fields(d,{'attempt_id'},{'attempt_id'});a=tx.get(safe_id(d['attempt_id']),'attempt')
    phase=a.get('phase')
    require(isinstance(phase,int) and 0<=phase<len(STEPS),'stale_attempt','This attempt record has no usable phase; record a new attempt.',409)
    require(current_attempt(tx,phase)['id']==a.get('id') and a.get('scope_revision')==tx.project().get('scope_revision'),'stale_attempt','Review the latest attempt for the current scope.',409)
    # These are disclosed checks of structure only; never a hidden keyword mastery score.
    words=len(str(a.get('content') or '').split())
    criteria=[{'criterion':c,'score':None,'comment':'Human or model review required; not evaluated by this structural check.'} for c in STEPS[phase]['rubric']]
    return tx.record('feedback',{'attempt_id':a.get('id'),'attempt_hash':a.get('content_hash'),'phase':phase,'origin':'structural','summary':f'{words} words recorded. Check each criterion and explain any revision. This check does not assess scientific correctness.','criteria':criteria,'next_question':STEPS[phase]['transfer'],'recommendation':'self_review','provisional':True})

def external_feedback(tx: Tx,d: dict):
    fields(d,{'attempt_id','reviewer','summary','criteria','next_question'},{'attempt_id','reviewer','summary','criteria'})
    a=tx.get(safe_id(d['attempt_id']),'attempt');phase=a.get('phase')
    require(isinstance(phase,int) and 0<=phase<len(STEPS),'stale_attempt','This attempt record has no usable phase; record a new attempt.',409)
    require(current_attempt(tx,phase)['id']==a.get('id') and a.get('scope_revision')==tx.project().get('scope_revision'),'stale_attempt','Review the latest attempt for the current scope.',409)
    criteria=d['criteria'];require(isinstance(criteria,list) and len(criteria)==len(STEPS[phase]['rubric']),'invalid_rubric','One assessment is required per criterion.')
    rows=[]
    for name,r in zip(STEPS[phase]['rubric'],criteria):
        fields(r,{'score','comment'},{'score','comment'});rows.append({'criterion':name,'score':integer(r['score'],'score',0,4),'comment':text(r['comment'],'comment',2000)})
    return tx.record('feedback',{'attempt_id':a.get('id'),'attempt_hash':a.get('content_hash'),'phase':phase,'origin':'operator-entered external review','reviewer':text(d['reviewer'],'reviewer',200),'summary':text(d['summary'],'summary',10000),'criteria':rows,'next_question':text(d.get('next_question','What will you change?'),'next question',2000),'provisional':True})

def advance(tx: Tx,d: dict):
    fields(d,{'attempt_id','feedback_id','reflection','acknowledge'},{'attempt_id','feedback_id','reflection','acknowledge'})
    require(d['acknowledge'] is True,'confirmation_required','Explicitly acknowledge that this records practice, not independent mastery.',409)
    p=tx.project();require(p.get('mode')!='autonomous','mode_mismatch','Autonomous work cannot advance learner progress.',409)
    phase=project_phase(p)
    require(phase<12,'already_complete','This practice project is complete.',409)
    a=tx.get(safe_id(d['attempt_id']),'attempt');f=tx.get(safe_id(d['feedback_id']),'feedback')
    latest=current_attempt(tx,phase)
    require(a.get('phase')==phase and latest and latest['id']==a['id'],'stale_attempt','The current step requires its latest attempt.',409)
    require(f.get('attempt_id')==a.get('id') and f.get('attempt_hash')==a.get('content_hash') and a.get('scope_revision')==p.get('scope_revision'),'stale_feedback','Feedback is not for this exact attempt and scope.',409)
    artifacts_for_phase(tx,phase)
    record=tx.record('checkpoint',{'phase':phase,'attempt_id':a.get('id'),'feedback_id':f.get('id'),'reflection':text(d['reflection'],'reflection',5000,10),'credit':'guided practice only'})
    gates=p.get('gates') if isinstance(p.get('gates'),dict) else {}
    gates[str(phase)]=record['id'];p['gates']=gates;p['phase']=phase+1;tx.set_project(p);return record

def save_protocol(tx: Tx,d: dict):
    fields(d,{'content','primary_outcome','stopping_rule','planned'},{'content','primary_outcome','stopping_rule'})
    require_quiescent(tx)
    p=tx.project();row=tx.record('protocol',{'content':text(d['content'],'protocol',30000,10),'primary_outcome':text(d['primary_outcome'],'primary outcome',2000),'stopping_rule':text(d['stopping_rule'],'stopping rule',2000),'declared_before_results':not bool(tx.list('run')),'note':'A local prospective plan is not an external preregistration.','scope_revision':p.get('scope_revision',0)+1})
    invalidate(p,3);p['scope_revision']=p.get('scope_revision',0)+1;tx.set_project(p);return row

def save_source(tx: Tx,d: dict):
    fields(d,{'title','url','doi','access','passage','location','license','limitations','retracted'},{'title','url','access'})
    from .evidence import canonical_doi,duplicate_candidates
    doi=canonical_doi(d.get('doi',''))
    duplicates=duplicate_candidates(tx,doi,str(d.get('title','')))
    access=choice(d['access'],'access',['metadata','abstract','full_text','provided_material'])
    passage=text(d.get('passage',''),'passage',20000,0);location=text(d.get('location',''),'location',2000,0)
    if passage:require(bool(location),'missing_location','A passage needs a location.')
    retract=d.get('retracted',False);require(type(retract) is bool,'invalid_boolean','retracted must be boolean.')
    return tx.record('source',{'title':text(d['title'],'title',1000),'url':check_url(d['url']),'doi':doi,'possible_duplicate_ids':duplicates,'access':access,'passage':passage,'location':location,'license':text(d.get('license','unknown — do not redistribute full text'),'license',1000),'limitations':text(d.get('limitations',''),'limitations',5000,0),'retracted':retract,'verification':'operator-supplied; not independently verified','retrieved_at':now()})

def annotate_source(tx: Tx,d: dict):
    fields(d,{'source_id','retracted','reason'},{'source_id','retracted','reason'})
    require(type(d['retracted']) is bool,'invalid_boolean','Use a JSON boolean.')
    require_quiescent(tx)
    source=tx.get(safe_id(d['source_id']),'source')
    source.update(retracted=d['retracted'],status_review=text(d['reason'],'source status review',10000,10),status_review_origin='operator attestation',status_reviewed_at=now())
    p=tx.project();p['scope_revision']=p.get('scope_revision',0)+1;invalidate(p,1);tx.set_project(p)
    return tx.update(source['id'],source)


def resolve_job(tx: Tx,d: dict):
    fields(d,{'job_id','reason','confirmed_stopped'},{'job_id','reason','confirmed_stopped'})
    require(d['confirmed_stopped'] is True,'confirmation_required','Confirm that the remote or prior work has stopped.')
    job=tx.get(safe_id(d['job_id']),'job')
    require(job['status']=='interrupted','invalid_state','Only interrupted work needs this resolution.',409)
    job['resolution']={'reason':text(d['reason'],'verification details',10000,20),'origin':'operator attestation, not an automatic remote probe','confirmed_stopped':True,'at':now()}
    return tx.update(job['id'],job)


def save_claim(tx: Tx,d: dict):
    fields(d,{'statement','source_ids','run_ids','limitations','relation'},{'statement','source_ids','run_ids','limitations'})
    refs=owned(tx,d['source_ids'],('source',))+owned(tx,d['run_ids'],('run','investigation'))
    require(bool(refs),'missing_evidence','Link at least one source or executed run.')
    for r in refs:
        if r['kind']=='run':require(r.get('status')=='completed','unexecuted_evidence','An incomplete run is not result evidence.')
    return tx.record('claim',{'statement':text(d['statement'],'claim',10000),'source_ids':d['source_ids'],'run_ids':d['run_ids'],'limitations':text(d['limitations'],'limitations',10000),'relation':choice(d.get('relation','proposed'),'relation',['proposed','supported_by_operator_review','contradicted','unresolved']),'verification':'Human-entered interpretation; model triage is advisory.'})

def save_manuscript(tx: Tx,d: dict):
    fields(d,{'section','content','claim_ids','run_ids'},{'section','content'})
    claims=d.get('claim_ids',[]);runs=d.get('run_ids',[]);owned(tx,claims,('claim',));owned(tx,runs,('run','investigation'))
    return tx.record('manuscript',{'section':choice(d['section'],'section',['title','abstract','introduction','related_work','methods','results','discussion','limitations','contributions','disclosures']),'content':text(d['content'],'section',60000),'claim_ids':claims,'run_ids':runs,'status':'private draft'})

def adopt_draft(tx: Tx,d: dict):
    fields(d,{'suggestion_id','content_hash','reason'},{'suggestion_id','content_hash','reason'})
    suggestion=tx.get(safe_id(d['suggestion_id']),'draft_suggestion')
    require(d['content_hash']==suggestion['content_hash'],'stale_approval','The draft hash does not match.',409)
    row=save_manuscript(tx,{k:suggestion[k] for k in ('section','content','claim_ids','run_ids')})
    row.update(origin='model suggestion explicitly adopted by operator',suggestion_id=suggestion['id'],adoption_reason=text(d['reason'],'review rationale',5000,10),status='adopted draft; not publication approval')
    return tx.update(row['id'],row)


def venue(tx: Tx,d: dict):
    fields(d,{'name','official_url','policy_url','notes','reviewed_on'},{'name','official_url','policy_url','notes'})
    return tx.record('venue',{'name':text(d['name'],'venue',300),'official_url':check_url(d['official_url']),'policy_url':check_url(d['policy_url']),'notes':text(d['notes'],'scope, fees, policy and rights checklist',10000),'reviewed_on':now(),'status':'planning only; no submission'})

def assessment(tx: Tx,d: dict):
    fields(d,{'task','answer','assistance','confidence','reviewer','score','rationale','appeal'},{'task','answer','assistance','confidence'})
    assist=choice(d['assistance'],'assistance',['none declared','hint','worked example','model assisted'])
    score=d.get('score');require(score is None or type(score) is int and 0<=score<=4,'invalid_score','Score must be 0–4 or null.')
    if score is not None:require(d.get('reviewer') and d.get('rationale'),'missing_rationale','A score requires a named reviewer and rationale.')
    return tx.record('assessment',{'task':text(d['task'],'task',10000),'answer':text(d['answer'],'answer',30000),'assistance':assist,'confidence':integer(d['confidence'],'confidence',0,100),'reviewer':text(d.get('reviewer',''),'reviewer',300,0),'score':score,'rationale':text(d.get('rationale',''),'rationale',10000,0),'appeal':text(d.get('appeal',''),'appeal',5000,0),'verification':'self-declared assessment conditions; not certification','review_due':(datetime.now(timezone.utc)+timedelta(days=3)).isoformat()})

def request_capability(tx: Tx,d: dict):
    fields(d,{'name','purpose','source','cost','permissions','alternative'},{'name','purpose','source','cost','permissions','alternative'})
    return tx.record('capability_request',{k:text(v,k,6000) for k,v in d.items()}|{'status':'requested','execution':'No automatic install, purchase, external account change or terms acceptance.'})

def note(tx: Tx,d: dict):
    fields(d,{'content','kind'},{'content'})
    return tx.record('note',{'content':text(d['content'],'note',20000),'category':choice(d.get('kind','research'),'note kind',['research','reflection','revision','setback','next_action'])})

def propose_candidate(tx: Tx,d: dict):
    fields(d,{'prompt','hypothesis','evidence_ids'},{'prompt','hypothesis','evidence_ids'})
    refs=owned(tx,d['evidence_ids'],('feedback','note','triage','run','report'))
    require(bool(refs),'missing_evidence','Link a concrete correction or failure record before proposing an improvement.')
    prompt=text(d['prompt'],'candidate prompt',8000,20)
    p=tx.project();base=active_prompt(tx)
    require(prompt!=base,'identical_candidate','Candidate is identical to the active prompt.')
    return tx.record('candidate',{'target':'evidence-triage','prompt':prompt,'hash':digest(prompt),'baseline_prompt':base,'baseline_hash':digest(base),'hypothesis':text(d['hypothesis'],'hypothesis',6000),'evidence_ids':d['evidence_ids'],'status':'proposed'})

def active_prompt(tx: Tx) -> str:
    p=tx.project()
    if p.get('active_policy'):return tx.get(p['active_policy'],'candidate')['prompt']
    return BASELINE_PROMPT


def rollback(tx: Tx,d: dict):
    fields(d,{'reason'},{'reason'});require(not has_active(tx),'project_busy','Wait for active jobs to stop before rollback.',409)
    p=tx.project();require(p.get('active_policy') is not None,'no_active_candidate','No promoted candidate is active.',409)
    promotions=tx.list('promotion');previous=next((r['previous'] for r in reversed(promotions) if r['candidate_id']==p['active_policy']),None)
    old=p['active_policy'];p['active_policy']=previous;p['canary_remaining']=0;tx.set_project(p)
    return tx.record('rollback',{'from':old,'to':previous,'reason':text(d['reason'],'rollback reason',5000)})


def plan_job(tx: Tx,d: dict):
    from .planning import plan
    return plan(tx,d)


def start_job(tx: Tx,d: dict):
    fields(d,{'plan_id','plan_hash','confirm'},{'plan_id','plan_hash','confirm'})
    require(d['confirm'] is True,'confirmation_required','Explicitly approve the displayed plan.')
    admit(tx)
    plan=tx.get(d['plan_id'],'plan');p=tx.project()
    require(plan['status']=='awaiting_approval','approval_consumed','This plan was already used.',409)
    require(d['plan_hash']==plan['hash'] and digest(plan['scope'])==plan['hash'],'stale_approval','The plan hash does not match.',409)
    require(datetime.now(timezone.utc)<datetime.fromisoformat(plan['expires_at']),'approval_expired','The plan expired.',409)
    require(plan['scope']['scope_revision']==p.get('scope_revision') and plan['scope']['mode']==p.get('mode'),'scope_changed','Project scope or mode changed; create another plan.',409)
    require(plan['scope'].get('execution_fingerprint')==execution_fingerprint(plan['scope']['kind']),'executor_changed','The executor changed since approval. Create a fresh plan.',409)
    if 'policy_hash' in plan['scope']: require(plan['scope']['policy_hash']==digest(active_prompt(tx)),'baseline_changed','The active prompt changed. Create a fresh plan.',409)
    from .planning import reserve_suite
    reserve_suite(tx,plan['scope'])
    if plan['scope']['kind']=='triage':
        from .improvement import canary_admit
        canary_admit(tx)
    plan['status']='consumed';tx.update(plan['id'],plan)
    return tx.record('job',{'plan_id':plan['id'],'scope':plan['scope'],'status':'queued','cursor':0,'calls':0,'outputs':[],'external_runs':[],'started_at':None,'seconds_used':0,'cancel_requested':False,'pause_requested':False,'error':None,'retries':0})


def save_investigation(tx: Tx,d: dict):
    fields(d,{'type','content','source_ids','limitations'},{'type','content','source_ids','limitations'})
    owned(tx,d['source_ids'],('source',))
    return tx.record('investigation',{'type':choice(d['type'],'investigation type',['proof','screening','qualitative_analysis','replication_observation']),'content':text(d['content'],'investigation',40000,20),'source_ids':d['source_ids'],'limitations':text(d['limitations'],'limitations',10000),'verification':'Operator-documented investigation, not an automatically verified proof or empirical result.'})

COMMANDS={'source.annotate':annotate_source,'job.resolve':resolve_job,'draft.adopt':adopt_draft,'investigation.save':save_investigation,'project.update':set_project,'attempt.save':save_attempt,'assistance.record':assistance,'feedback.structural':structural_feedback,'feedback.external':external_feedback,'step.advance':advance,'protocol.save':save_protocol,'source.save':save_source,'claim.save':save_claim,'manuscript.save':save_manuscript,'venue.save':venue,'assessment.save':assessment,'capability.request':request_capability,'note.save':note,'candidate.propose':propose_candidate,'candidate.rollback':rollback,'job.plan':plan_job,'job.start':start_job}

# Explicitly registered extensions; no plugin discovery or arbitrary code loading.
from . import learning as _learning, evidence as _evidence, lifecycle as _lifecycle, improvement as _improvement
COMMANDS.update({
 'practice.start':_learning.start,'practice.answer':_learning.answer,'practice.help':_learning.help_task,
 'practice.withdraw':_learning.withdraw,'module.access':_learning.module_access,'transfer.review':_learning.transfer_review,
 'document.quote':_evidence.quote_document,'support.review':_evidence.review_support,'screening.save':_evidence.screening_decision,
 'project.archive':_lifecycle.archive_project,'project.restore':_lifecycle.restore_project,
 'suite.create':_improvement.create_suite,'candidate.promote':_improvement.promote_checked,'canary.review':_improvement.canary_review,
})

from .importing import adopt as _adopt_archive
COMMANDS['archive.adopt']=_adopt_archive
