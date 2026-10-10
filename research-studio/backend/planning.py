"""One approved execution contract for every job and resume path."""
from __future__ import annotations
from datetime import datetime,timedelta,timezone
import re
from .common import fields,require,choice,text,integer,digest,moment
from .admission import require_quiescent
from .context import projection
from .providers import CROSSREF_DISABLED, crossref_allowed

MODEL_KINDS=frozenset({'research','campaign','feedback','triage','evaluate','improve','write'})
LOCAL_KINDS=frozenset({'sampling','iris','docker','metadata'})
RESEARCH_RECORDS=('source','protocol','claim','run','investigation','passage','agent_read')


def validate_sampling(spec):
    fields(spec,{'n_small','n_large','repetitions','seed'},{'n_small','n_large','repetitions','seed'})
    integer(spec['n_small'],'small sample',2,2000);integer(spec['n_large'],'large sample',2,2000)
    integer(spec['repetitions'],'repetitions',2,2000);integer(spec['seed'],'seed',0,2**32-1)
    require(spec['repetitions']*(spec['n_small']+spec['n_large'])<=1000000,'computation_limit','Maximum one million generated observations per run.')


def validate_iris(spec):
    fields(spec,{'seeds','test_per_class'},{'seeds','test_per_class'})
    seeds=spec['seeds'];require(isinstance(seeds,list) and 1<=len(seeds)<=10,'invalid_seeds','Provide 1–10 seeds.')
    for seed in seeds:integer(seed,'seed',0,2**32-1)
    require(len(set(seeds))==len(seeds),'duplicate_seed','Seeds must be distinct.')
    integer(spec['test_per_class'],'test rows per class',5,25)


def challenge_available(tx,suite,candidate):
    suite_at,cand_at=moment(suite.get('created_at')),moment(candidate.get('created_at'))
    require(suite_at is not None and cand_at is not None,'damaged_timestamp','The stored suite or candidate is missing a usable timestamp; restore this home from a backup.',409)
    require(suite_at<cand_at,'suite_not_prospective','Create the independent challenge suite before proposing the candidate.',409)
    uses=tx.list('suite_reservation')
    require(not any(r['suite_hash']==suite['hash'] and r['candidate_id']!=candidate['id'] for r in uses),'suite_consumed','This challenge suite was used for another candidate. Use fresh independent cases rather than tune repeatedly against it.',409)


def reserve_suite(tx,scope):
    if scope['kind']=='evaluate' and scope.get('evaluation_suite'):
        suite=tx.get(scope['evaluation_suite']['id'],'challenge_suite');candidate=tx.get(scope['spec']['candidate_id'],'candidate')
        require(suite['hash']==scope['evaluation_suite']['hash'],'suite_changed','Challenge suite changed.',409)
        challenge_available(tx,suite,candidate)
        if not any(r['suite_hash']==suite['hash'] and r['candidate_id']==candidate['id'] for r in tx.list('suite_reservation')):
            tx.record('suite_reservation',{'suite_id':suite['id'],'suite_hash':suite['hash'],'candidate_id':candidate['id'],'notice':'One prospective candidate per suite; repeated comparisons of that candidate remain explicitly budgeted.'})


def plan(tx,d):
    from .engine import active_prompt,current_attempt,owned,execution_fingerprint
    fields(d,{'kind','spec'},{'kind','spec'});p=tx.project();kind=choice(d['kind'],'job kind',sorted(MODEL_KINDS|LOCAL_KINDS))
    spec=d['spec'];require(isinstance(spec,dict),'invalid_spec','Job spec must be an object.')
    extra_scope={}
    if kind=='sampling':validate_sampling(spec)
    elif kind=='iris':validate_iris(spec)
    elif kind=='docker':
        fields(spec,{'code','image','seconds'},{'code','image','seconds'});text(spec['code'],'code',50000);integer(spec['seconds'],'seconds',1,120)
        require(isinstance(spec['image'],str) and re.fullmatch(r'sha256:[a-f0-9]{64}',spec['image']) is not None,'image_pin_required','Use a locally present immutable Docker image ID. No pull is performed.')
    elif kind=='metadata':
        fields(spec,{'query','limit'},{'query','limit'});text(spec['query'],'query',1000);integer(spec['limit'],'limit',1,20)
        require(crossref_allowed(),'external_network_disabled',CROSSREF_DISABLED,403)
    else:
        base={'max_calls','seconds','tokens','model'}
        required={'research':set(),'feedback':{'attempt_id'},'triage':{'claim_id'},'evaluate':{'candidate_id'},'improve':{'evidence_ids'},'write':{'section'},'campaign':{'rounds','document_ids','experiments'}}[kind]
        optional={'suite_id','repetitions'} if kind=='evaluate' else {'input_ids'} if kind in ('research','write','campaign') else set()
        fields(spec,base|required|optional,base|required)
        integer(spec['max_calls'],'max calls',1,160);integer(spec['seconds'],'seconds',60,7200);integer(spec['tokens'],'token budget per call',1000,16000);text(spec['model'],'model',100)
        if kind in ('research','campaign'):
            require(p.get('mode')=='autonomous','mode_mismatch','Switch to autonomous mode before planning an autonomous campaign.',409)
            require(spec['max_calls']>=3,'insufficient_budget','Reserve calls for research and review.')
        if kind=='feedback':
            a=tx.get(spec['attempt_id'],'attempt')
            require(current_attempt(tx,a['phase'])['id']==a['id'] and a['scope_revision']==p.get('scope_revision'),'stale_attempt','Review the latest attempt for the current scope.',409)
            extra_scope['attempt']=a
        elif kind=='triage':
            from .improvement import canary_admit
            canary_admit(tx);claim=tx.get(spec['claim_id'],'claim')
            extra_scope['claim']=claim;extra_scope['input_records']=[projection(tx.get(rid)) for rid in claim['source_ids']+claim['run_ids']]
            extra_scope['candidate_id']=p.get('active_policy');extra_scope['canary']=p.get('canary_remaining',0)>0
        elif kind=='write':
            choice(spec['section'],'section',['abstract','introduction','related_work','methods','results','discussion','limitations','contributions','disclosures'])
            require(bool(tx.list('claim')) or spec['section'] in ('methods','limitations','disclosures'),'missing_evidence','Record evidence-linked claims before drafting this section.',409)
        elif kind=='improve':
            refs=owned(tx,spec['evidence_ids'],('feedback','note','triage','report'))
            require(bool(refs),'missing_evidence','Select a recorded failure or correction first.')
            extra_scope['episodes']=[projection(r) for r in refs]
        elif kind=='evaluate':
            from .improvement import evaluation_work
            candidate=tx.get(spec['candidate_id'],'candidate')
            require(candidate['baseline_hash']==digest(active_prompt(tx)),'baseline_changed','Re-propose against the current prompt.',409)
            suite=tx.get(spec['suite_id'],'challenge_suite') if spec.get('suite_id') else None
            repetitions=integer(spec.get('repetitions',2),'repetitions',2,3)
            if suite:challenge_available(tx,suite,candidate)
            needed=len(evaluation_work(suite,repetitions))
            require(spec['max_calls']>=needed,'insufficient_budget',f'This comparison requires {needed} calls.')
            extra_scope.update(candidate=candidate,evaluation_suite=suite,evaluation_repetitions=repetitions,required_calls=needed)
        elif kind=='campaign':
            rounds=integer(spec['rounds'],'rounds',1,8)
            require(spec['max_calls']>=rounds+2,'insufficient_budget','Reserve one choice call per round plus two calls for synthesis and criticism.')
            docs=owned(tx,spec['document_ids'],('document',));require(len(docs)<=6,'document_limit','At most six approved documents per campaign.')
            inventory=[]
            for doc in docs:
                for page in range(1,len(doc['pages'])+1):
                    inventory.append({'action_id':f'page:{doc["id"]}:{page}','tool':'document','document_id':doc['id'],'source_id':doc['source_id'],'document_hash':digest(doc),'filename':doc['filename'],'page':page,'available_characters':len(doc['pages'][page-1]),'maximum_characters_sent':12000})
            require(len(inventory)<=40,'document_limit','At most forty document pages per campaign; import a selected chapter or smaller document set.')
            experiments=spec['experiments'];require(isinstance(experiments,list) and len(experiments)<=5,'experiment_limit','At most five fixed experiments.')
            seen=set()
            for index,exp in enumerate(experiments):
                fields(exp,{'tool','spec'},{'tool','spec'});tool=choice(exp['tool'],'experiment',['sampling','iris'])
                (validate_sampling if tool=='sampling' else validate_iris)(exp['spec'])
                require(digest(exp) not in seen,'duplicate_action','Duplicate experiments are not allowed; declare distinct parameters when testing robustness.')
                seen.add(digest(exp));inventory.append({'action_id':f'experiment:{index+1}','tool':tool,'spec':exp['spec']})
            require(inventory,'empty_campaign','Provide approved document pages or at least one fixed experiment.')
            extra_scope['action_inventory']=inventory
    scope={'kind':kind,'spec':spec,'scope_revision':p.get('scope_revision'),'question':p.get('question'),'mode':p.get('mode'),'execution_fingerprint':execution_fingerprint(kind),**extra_scope}
    scope['protocol_record_hashes']={r['id']:digest(r) for r in tx.list('protocol')[-1:]}
    if kind in ('triage','evaluate','improve'):
        scope['policy_hash']=digest(active_prompt(tx));scope['active_prompt']=active_prompt(tx)
    if kind in ('research','write','campaign'):
        eligible=[r for r in tx.list() if r['kind'] in RESEARCH_RECORDS]
        chosen=owned(tx,spec['input_ids'],RESEARCH_RECORDS) if 'input_ids' in spec else eligible[-16:]
        require(len(chosen)<=40,'context_limit','Select at most forty input records.')
        scope['input_records']=[projection(r) for r in chosen];scope['omitted_eligible_records']=len(eligible)-len(chosen)
    # A research plan names Crossref, and the run calls it, only while the operator's
    # opt-in is on at plan time AND at run time (backend/jobs.py).
    if kind=='research':scope['crossref']=crossref_allowed()
    scope['data_destinations']=(['Crossref: approved query'] if kind=='metadata' else (['Crossref: project question'] if scope.get('crossref') else [])+['Configured KiroCrew provider: approved projections and generated reports'] if kind=='research' else ['Configured KiroCrew provider: approved context, selected document text and fixed-experiment outputs'] if kind=='campaign' else ['Configured KiroCrew provider: approved task-specific records (evaluation answer keys are withheld)'] if kind in MODEL_KINDS else ['Local reviewed execution only'])
    scope['resource_notice']='Call/token settings are requested ceilings, not a hard currency spending limit; provider-side accounting and model resolution must be verified on the target host.'
    require(len(__import__('json').dumps(scope))<=1_800_000,'context_limit','The approved context is too large; select fewer records or shorter material.',413)
    return tx.record('plan',{'scope':scope,'hash':digest(scope),'expires_at':(datetime.now(timezone.utc)+timedelta(minutes=30)).isoformat(),'status':'awaiting_approval','notice':'Review the exact scope and destinations. No publication, arbitrary tool installation, unrestricted shell or learner-credit change is authorized. Host-injected memory must be inspected separately.'})
