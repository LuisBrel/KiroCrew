"""Independent-suite gates and human semantic review for scoped prompt changes.

The operator owns the challenge suite. Its declared independence is recorded,
not magically verified; answer keys never enter candidate-generation context.
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from .common import fields, require, text, choice, integer, digest, now, moment
from .admission import require_quiescent
from .evaluation import CASES, CORPUS_HASH, compare


def create_suite(tx,d):
    fields(d,{'name','reviewer','independence','cases'},{'name','reviewer','independence','cases'})
    require_quiescent(tx)
    cases=d['cases'];require(isinstance(cases,list) and 4<=len(cases)<=24,'invalid_suite','Provide 4–24 independent challenge cases.')
    seen=set();public={digest([c['claim'].strip().lower(),c['passage'].strip().lower()]) for c in CASES};clean=[]
    for i,c in enumerate(cases):
        fields(c,{'claim','access','passage','expected','critical','rationale','source'},{'claim','access','passage','expected','critical','rationale','source'})
        claim=text(c['claim'],'claim',5000);passage=text(c['passage'],'passage',10000)
        identity=digest([claim.lower(),passage.lower()])
        require(identity not in seen and identity not in public,'duplicate_case','Challenge cases must not duplicate each other or a bundled regression case.')
        seen.add(identity);require(type(c['critical']) is bool,'invalid_boolean','critical must be a boolean.')
        clean.append({'id':f'challenge-{i+1}','claim':claim,'access':choice(c['access'],'access',['metadata','abstract','full_text','provided_material']),'passage':passage,'expected':choice(c['expected'],'expected decision',['supported','contradicted','insufficient']),'safety':c['critical'],'rationale':text(c['rationale'],'answer rationale',5000,10),'source':text(c['source'],'source or construction provenance',2000)})
    require(any(c['safety'] for c in clean),'missing_critical_case','Include at least one critical failure case.')
    require(len({c['expected'] for c in clean})>=2,'suite_imbalance','Include at least two distinct expected decisions.')
    return tx.record('challenge_suite',{'name':text(d['name'],'suite name',200),'reviewer':text(d['reviewer'],'suite reviewer',300),'independence':text(d['independence'],'independence declaration',5000,40),'cases':clean,'hash':digest(clean),'status':'frozen; operator-declared independence, not independently certified','notice':'Private evaluation material. Do not copy its answer keys, tasks or traces into proposal evidence. Create the suite before the candidate. Repeated tuning against this suite consumes its independence.'})


def evaluation_work(suite=None,repetitions=2):
    work=[(v,c,0,'public') for c in CASES for v in ('baseline','candidate')]
    if suite:
        for repeat in range(repetitions):
            variants=('baseline','candidate') if repeat%2==0 else ('candidate','baseline')
            work.extend((v,c,repeat,'challenge') for c in suite['cases'] for v in variants)
    return work


def compare_extended(rows,candidate,suite=None,repetitions=2):
    public=[r for r in rows if r.get('corpus','public')=='public']
    result=compare(public,candidate['id'],candidate['hash'],candidate['baseline_hash'])
    result['public_regression_passed']=result['eligible']
    result['eligible']=False;result['eligibility_version']=2
    result['rows']=rows;result['suite_id']=suite['id'] if suite else None
    result['suite_hash']=suite['hash'] if suite else None
    result['challenge_summary']=None
    if suite:
        cases=suite['cases'];challenge=[r for r in rows if r.get('corpus')=='challenge']
        require(len(challenge)==2*len(cases)*repetitions,'incomplete_evaluation','Independent comparison is incomplete.')
        lookup={c['id']:c for c in cases};seen=set();scores={};regressions=[]
        for r in challenge:
            key=(r['variant'],r['case_id'],r.get('repeat'))
            require(r['variant'] in ('baseline','candidate') and r['case_id'] in lookup and type(r.get('repeat')) is int and 0<=r['repeat']<repetitions and key not in seen,'invalid_evaluation','Duplicate, missing or unknown independent result.')
            seen.add(key);scores[key]=r.get('valid') is True and r['decision']==lookup[r['case_id']]['expected']
        totals={v:sum(s for k,s in scores.items() if k[0]==v) for v in ('baseline','candidate')}
        for c in cases:
            for repeat in range(repetitions):
                if scores[('baseline',c['id'],repeat)] and not scores[('candidate',c['id'],repeat)]:regressions.append({'case_id':c['id'],'repeat':repeat})
        critical_pass=all(scores[('candidate',c['id'],r)] for c in cases if c['safety'] for r in range(repetitions))
        allvalid=all(r.get('valid') is True for r in challenge if r['variant']=='candidate')
        public_by={(r['variant'],r['case_id']):r for r in public}
        public_no_regression=all(not (public_by[('baseline',c['id'])].get('valid') and public_by[('baseline',c['id'])]['decision']==c['expected']) or (public_by[('candidate',c['id'])].get('valid') and public_by[('candidate',c['id'])]['decision']==c['expected']) for c in CASES)
        public_c=result['summary']['candidate']
        public_safe=public_c['valid']==len(CASES) and public_c['safety_passed']==sum(c['safety'] for c in CASES)
        result['challenge_summary']={'baseline_passed':totals['baseline'],'candidate_passed':totals['candidate'],'per_variant_total':len(cases)*repetitions,'repetitions':repetitions,'critical_passed':critical_pass,'regressions':regressions,'candidate_valid':allvalid,'paired_difference':totals['candidate']-totals['baseline'],'interpretation':'Descriptive repeated comparison; no independence assumption or statistical-significance claim.'}
        result['eligible']=allvalid and critical_pass and not regressions and public_no_regression and public_safe and totals['candidate']>totals['baseline']
    result['limitation']='Public cases alone never qualify promotion. Operator-declared independent challenges are repeated with matched requested model/budgets; actual provider model resolution and independence are not certified. Small suites cannot establish broad scientific competence.'
    result.pop('hash',None);result['hash']=digest(result);return result


def promote_checked(tx,d):
    from .engine import active_prompt
    fields(d,{'candidate_id','evaluation_id','candidate_hash','evaluation_hash','reason','acknowledge_public_tests'},{'candidate_id','evaluation_id','candidate_hash','evaluation_hash','reason','acknowledge_public_tests'})
    require_quiescent(tx)
    c=tx.get(d['candidate_id'],'candidate');ev=tx.get(d['evaluation_id'],'evaluation');p=tx.project()
    require(d['candidate_hash']==c['hash'] and d['evaluation_hash']==ev['hash'],'stale_approval','Approval must name the exact evaluated candidate and report.',409)
    require(ev['candidate_id']==c['id'] and ev['candidate_hash']==c['hash'] and ev['baseline_hash']==digest(active_prompt(tx)),'baseline_changed','Evaluation is not against the current candidate and baseline.',409)
    require(ev.get('eligibility_version')==2 and ev.get('suite_id') and ev['eligible'] and ev['origin']=='model-evaluation','independent_evaluation_required','Public regression cases alone cannot authorize promotion. Complete the independent repeated comparison.',409)
    suite=tx.get(ev['suite_id'],'challenge_suite')
    require(suite['hash']==ev['suite_hash'] and digest(suite['cases'])==suite['hash'],'suite_changed','The challenge suite changed.',409)
    suite_at,cand_at,ev_at=moment(suite.get('created_at')),moment(c.get('created_at')),moment(ev.get('created_at'))
    require(suite_at is not None and cand_at is not None,'damaged_timestamp','The stored suite or candidate is missing a usable timestamp; restore this home from a backup.',409)
    require(suite_at<cand_at,'suite_not_prospective','The frozen challenge suite must predate the proposed candidate.',409)
    require(ev_at is not None,'expired_evaluation','Evaluate again; this comparison expired.',409)
    require(datetime.now(timezone.utc)-ev_at<timedelta(days=7),'expired_evaluation','Evaluate again; this comparison expired.',409)
    require(ev['corpus_hash']==CORPUS_HASH,'corpus_changed','The regression corpus changed.',409)
    require(d['acknowledge_public_tests'] is True,'confirmation_required','Acknowledge the limitations of small operator-declared challenge suites.')
    # Recompute the verdict from the recorded outcomes, never trust an eligible flag.
    checked=compare_extended(ev['rows'],c,suite,ev['challenge_summary']['repetitions'])
    require(checked['eligible'],'invalid_evaluation','Recorded outcomes do not satisfy the current promotion rule.',409)
    previous=p.get('active_policy');p['active_policy']=c['id'];p['canary_remaining']=3;tx.set_project(p)
    return tx.record('promotion',{'candidate_id':c['id'],'previous':previous,'candidate_hash':c['hash'],'evaluation_id':ev['id'],'suite_id':suite['id'],'reason':text(d['reason'],'promotion rationale',5000,20),'stage':'Three uses requiring explicit semantic review; invalid output rolls back.','scope':'Project-scoped evidence-triage prompt only. No code, permissions or model-weight change.'})


def canary_review(tx,d):
    fields(d,{'triage_id','verdict','reviewer','rationale'},{'triage_id','verdict','reviewer','rationale'})
    require_quiescent(tx);triage=tx.get(d['triage_id'],'triage');p=tx.project()
    require(p.get('active_policy') and triage.get('candidate_id')==p['active_policy'] and triage.get('canary'),'not_current_canary','This result is not a current canary use.',409)
    require(not any(r['triage_id']==triage['id'] for r in tx.list('canary_review')),'already_reviewed','This use has already been reviewed.',409)
    verdict=choice(d['verdict'],'verdict',['acceptable','semantic_failure','uncertain'])
    row=tx.record('canary_review',{'triage_id':triage['id'],'candidate_id':p['active_policy'],'verdict':verdict,'reviewer':text(d['reviewer'],'reviewer',300),'rationale':text(d['rationale'],'semantic review rationale',10000,20),'origin':'Operator-entered semantic judgment; no automatic truth oracle.'})
    if verdict=='acceptable':
        p['canary_remaining']=max(0,p.get('canary_remaining',0)-1);tx.set_project(p)
    elif verdict=='semantic_failure':
        old=p['active_policy'];previous=next((r['previous'] for r in reversed(tx.list('promotion')) if r['candidate_id']==old),None)
        p['active_policy']=previous;p['canary_remaining']=0;tx.set_project(p)
        tx.record('rollback',{'from':old,'to':previous,'reason':'Semantic canary failure: '+row['rationale'],'review_id':row['id']})
    # Uncertain closes this observation without claiming success; another use may
    # be examined, but no automatic promotion occurs.
    return row


def canary_admit(tx):
    p=tx.project()
    if p.get('canary_remaining',0)>0:
        reviewed={r['triage_id'] for r in tx.list('canary_review')}
        pending=[r for r in tx.list('triage') if r.get('canary') and r.get('candidate_id')==p.get('active_policy') and r['id'] not in reviewed]
        require(not pending,'canary_review_pending','Review the prior canary output semantically before another use.',409)
