"""Prerequisite-aware formative practice with observable, explicitly limited scores.

No agent can mark practice complete. Numerical/choice answers are evaluated by
fixed functions; open reasoning receives only a named operator-entered review.
Expected answers are recomputed and never stored in an unanswered record.
"""
from __future__ import annotations
import json, math, random, secrets
from pathlib import Path
from fractions import Fraction
from datetime import datetime, timedelta, timezone
from .common import StudioError, fields, require, text, choice, integer, digest, now

MODULES = json.loads((Path(__file__).resolve().parents[1]/'curriculum/modules.json').read_text(encoding='utf-8'))['modules']
BY_ID = {m['id']:m for m in MODULES}
SPACING_DAYS = (1, 3, 7, 14, 30, 60)


def validate_graph(modules=MODULES):
    by={m['id']:m for m in modules};require(len(by)==len(modules),'curriculum_invalid','Duplicate module ID.')
    done=set();visiting=set()
    def visit(mid):
        require(mid in by,'curriculum_invalid','Unknown prerequisite: '+mid)
        require(mid not in visiting,'curriculum_invalid','Cyclic prerequisite graph.')
        if mid in done:return
        visiting.add(mid)
        for p in by[mid]['prerequisites']:visit(p)
        visiting.remove(mid);done.add(mid)
    for mid in by:visit(mid)
    return True


validate_graph()

# Short objective items test one explicit distinction. The requested justification
# is preserved but is NOT scored semantically by these answer-key checks.
CHOICES={
 'variables':('A table records time in milliseconds. What should you do before comparing it with seconds?', ['Convert both to a common unit.','Add the two columns unchanged.','Ignore units if both are numbers.'],0,'1000 milliseconds = 1 second. Convert units before numerical comparison.'),
 'sampling':('A voluntary survey of satisfied users estimates satisfaction for everyone. What is the main concern?', ['Selection bias.','The result is necessarily false.','A larger volunteer sample eliminates selection bias.'],0,'Who enters the sample affects inference. A larger biased sample need not correct selection bias.'),
 'questions':('Which question is most directly testable in a small defined study?', ['Under fixed splits, how does method A compare with B on the chosen error metric?','Which method is universally best?','Why is the world complex?'],0,'A testable question identifies a comparison, outcome and boundary. Broad questions can motivate narrower ones.'),
 'sources':('You found a matching DOI and title but no relevant passage. Does that verify a numerical claim?', ['No; bibliographic identity is not claim support.','Yes; DOI presence validates the claim.','Yes, if three agents agree.'],0,'Inspect relevant material and check the exact statement and scope. Metadata is not semantic evidence.'),
 'hypotheses':('Scores increased after an intervention without a comparison group. What is justified?', ['Several alternative explanations remain.','The intervention is proven causal.','Any before-after change is random.'],0,'Practice, selection, temporal changes or the intervention may explain the result. Design a discriminating comparison.'),
 'design':('A model will predict new patients. Which data split usually addresses that target better?', ['Keep each patient in only one split.','Randomly mix repeated measurements from each patient across splits.','Use the test set to select features.'],0,'Repeated measurements share information. The splitting unit should match the claimed generalization target.'),
 'code':('An experiment script exits with status 0. What has this established?', ['It completed without that process reporting an error; scientific validity is still unproven.','Its conclusions are correct.','The dataset is unbiased.'],0,'Execution status, scientific validity and learning are separate. Test transformations and assumptions too.'),
 'validation':('Where should preprocessing parameters be estimated in a held-out evaluation?', ['On training data only, then applied unchanged to test data.','On all data because it uses no labels.','On test data for maximum accuracy.'],0,'Data-dependent transformations can leak test information even when they do not use labels.'),
 'robustness':('An advantage disappears under a reasonable alternative analysis. What should the report do?', ['Report and investigate the sensitivity.','Omit the alternative because it is inconvenient.','Claim the preferred analysis proves universal superiority.'],0,'A sensitivity result helps establish boundaries. Hiding it biases the research record.'),
 'synthesis':('One small pilot found a higher mean score. Which conclusion fits?', ['An effect was observed under these study conditions; generality remains uncertain.','Every learner benefits in every subject.','All other evidence can be ignored.'],0,'Keep the claim within its actual population, method and uncertainty.'),
 'writing':('Your experiment tested one dataset. How should a superiority statement be scoped?', ['State the observed comparison on that dataset under the declared protocol.','Say the method is best across all possible data.','Replace the dataset name with a citation to sound general.'],0,'Writing must not expand a result beyond the evidence that supports it.'),
 'publication':('A manuscript is posted as an arXiv preprint. What does that alone establish?', ['Public preprint availability, not journal peer-review acceptance.','Journal acceptance.','Novelty and correctness have been certified.'],0,'Preprint, submission and acceptance are distinct statuses. Check the actual venue policies.'),
 'proof':('Which input refutes the claim “for every real x, x² > 0”?', ['x = 0.','x = 1.','x = −1.'],0,'At x=0, x²=0, which is not strictly greater than zero. One counterexample refutes a universal claim.'),
 'qualitative':('A participant calls an interface “fast”. Is this automatically a measured latency reduction?', ['No; perceived speed and measured latency are different constructs.','Yes; the word is a measurement.','The quotation should be removed.'],0,'Preserve context, distinguish observation from interpretation and examine alternatives.'),
 'systematic-review':('Two reviewers disagree on eligibility. What should the record show?', ['Both decisions and the documented resolution process.','Only the preferred decision, with no history.','An automatically fabricated consensus.'],0,'Disagreement is evidence about screening and should be resolved transparently according to the protocol.'),
 'improvement':('You repeatedly tune a prompt on the same public eight cases. What does a perfect score show?', ['Performance on those cases, not independent generalization.','Universal improvement.','The evaluator can now be removed.'],0,'Reused validation cases invite overfitting. Keep independent evaluation and measured costs and regressions.'),
 'defense':('What demonstrates stronger understanding of train-only preprocessing?', ['Explain the leakage mechanism and apply it to an unfamiliar repeated-measures setting.','Repeat “best practice” without explanation.','Paste the agent’s answer without reading it.'],0,'Transfer and explanation give stronger evidence than repetition, but one task still is not a doctorate.')
}


def _numeric(prompt, answer, solution, tolerance=0.000001):
    return {'prompt':prompt,'type':'number','answer':float(answer),'solution':solution,'tolerance':tolerance}


def problem(mid: str, seed: int) -> dict:
    require(isinstance(mid,str) and mid in BY_ID,'module_not_found','Unknown learning module.')
    rng=random.Random(seed)
    if mid=='arithmetic':
        a,b,c=[rng.randint(2,12) for _ in range(3)]
        return _numeric(f'Compute {a} + {b} × {c}. Show each step.',a+b*c,f'Multiply first: {b} × {c} = {b*c}. Then add: {a} + {b*c} = {a+b*c}.')
    if mid=='fractions':
        den=rng.choice([20,25,40,50,100]);n=rng.randint(1,den-1)
        return _numeric(f'{n} of {den} trials succeed. What percentage succeeded? Enter the percentage number, not the percent sign.',100*n/den,f'proportion = successes / trials = {n}/{den}. percentage = ({n}/{den}) × 100 = {100*n/den:g}%.')
    if mid=='means':
        vals=[rng.randint(1,20) for _ in range(4)]
        return _numeric(f'Find the arithmetic mean of {", ".join(map(str,vals))}.',sum(vals)/4,f'mean = sum / n = ({" + ".join(map(str,vals))}) / 4 = {sum(vals)} / 4 = {sum(vals)/4:g}.')
    if mid=='spread':
        a=rng.randint(2,12);d=rng.randint(1,5);v=[a,a+d,a+2*d]
        return _numeric(f'Find the sample variance of {v}. Use the n−1 denominator.',d*d,f'mean = {a+d}. Deviations are −{d}, 0, {d}. Squared deviations sum to {2*d*d}. Divide by n−1=2: sample variance = {d*d}. Its units are the squared measurement unit.')
    if mid=='probability':
        n=rng.choice([10,20,25]);yes=rng.randint(1,n-1)
        return _numeric(f'Among {n} selected positive cases, {yes} have condition C. What is the observed proportion with C among these positives? Enter a proportion from 0 to 1.',yes/n,f'Condition on the stated group: denominator = {n}, not all screened cases. Proportion = {yes}/{n} = {yes/n:g}. This observed proportion alone is not a universal probability.')
    if mid=='standard-error':
        factor=rng.choice([4,9,16]);n=rng.choice([10,20,30]);ratio=1/math.sqrt(factor)
        return _numeric(f'Assuming the same population standard deviation and independent samples, n grows from {n} to {n*factor}. What is SE_large / SE_small? Enter a decimal or fraction.',ratio,f'SE = σ/√n. Ratio = (σ/√{n*factor}) / (σ/√{n}) = √({n}/{n*factor}) = 1/√{factor} = {ratio:g}.')
    if mid=='uncertainty':
        est=rng.randint(10,40);se=rng.choice([1,2,3]);z=2
        return _numeric(f'For an illustrative normal approximation estimate ± 2×SE, estimate={est} and SE={se}. What is the upper endpoint?',est+z*se,f'upper = estimate + 2×SE = {est} + 2×{se} = {est+z*se}. This exercise does not establish whether the approximation is appropriate for a real dataset.')
    q,opts,ans,solution=CHOICES[mid];order=list(range(len(opts)));rng.shuffle(order)
    return {'prompt':q+' Select an option and explain why.','type':'choice','options':[opts[i] for i in order],'answer':order.index(ans),'solution':solution}


def state(tx) -> dict:
    outcomes=tx.list('practice_outcome'); tasks=tx.list('practice'); access=tx.list('module_access')
    result=[]
    for m in MODULES:
        relevant=[o for o in outcomes if o['module_id']==m['id']]
        correct=[o for o in relevant if o.get('correct') is True and not o.get('assisted') and o.get('module_hash')==digest(m)]
        days={str(o.get('created_at') or '')[:10] for o in correct}
        due=relevant[-1].get('review_due') if relevant else None
        result.append({'module_id':m['id'],'title':m['title'],'prerequisites':m['prerequisites'],'attempts':len(relevant),'unassisted_correct_checks':len(correct),'days_observed':len(days),'status':'retention observed on limited checks' if len(days)>=2 else 'initial limited check passed' if correct else 'practice recorded' if relevant else 'not assessed','review_due':due,'misconceptions':[o.get('diagnostic') for o in relevant[-5:] if not o.get('correct')],'open_task':next((p.get('id') for p in reversed(tasks) if p.get('module_id')==m['id'] and p.get('status')=='awaiting_attempt'),None)})
    passed={s['module_id'] for s in result if s['unassisted_correct_checks']>0}
    for s in result:s['missing_prerequisites']=[x for x in s['prerequisites'] if x not in passed]
    ready=[s for s in result if not s['missing_prerequisites']]
    due=[s for s in ready if s['review_due'] and s['review_due']<=now()]
    first=[s for s in ready if s['attempts']==0]
    recommend=[{'module_id':s['module_id'],'reason':'Scheduled revisit' if s in due else 'Next prerequisite-ready task'} for s in (due+first)[:3]]
    return {'modules':result,'recommendations':recommend,'notice':'Limited answer-key checks with self-declared conditions; no certification, causal learning claim or global ability score. Repeated choice items can be memorized.','spacing':'Transparent heuristic: 1, 3, 7, 14, 30, 60 days; not a fitted retention model.'}


def start(tx,d):
    fields(d,{'module_id','override_reason'},{'module_id'});mid=choice(d['module_id'],'module',list(BY_ID))
    require(tx.project()['mode']!='autonomous','mode_mismatch','Switch to a learning mode for learner practice.',409)
    cur=next(s for s in state(tx)['modules'] if s['module_id']==mid)
    if cur['open_task']:return tx.get(cur['open_task'],'practice')
    override=text(d.get('override_reason',''),'override reason',2000,0)
    require(not cur['missing_prerequisites'] or len(override)>=20,'prerequisites_pending','Practise the missing prerequisites, or explicitly document why to proceed: '+', '.join(cur['missing_prerequisites']),409)
    seed=secrets.randbits(32);q=problem(mid,seed)
    return tx.record('practice',{'module_id':mid,'seed':seed,'problem':{k:v for k,v in q.items() if k not in ('answer','solution','tolerance')},'module_hash':digest(BY_ID[mid]),'status':'awaiting_attempt','assistance':[],'override_reason':override,'prerequisites_at_start':cur['missing_prerequisites'],'scoring':'One limited numerical or choice answer; explanation is preserved but not automatically graded.'})


def assistance_list(p: dict) -> list:
    """The practice record's recorded assistance, or a fresh list.

    The store is owner-editable, so ``p['assistance']`` can be something other than
    a list after an edit: ``level not in p['assistance']`` then raised TypeError and
    the following ``.append`` an AttributeError, so recording help or module access
    failed with an unlabelled server error instead of recording the assistance.
    """
    value=p.get('assistance')
    return value if isinstance(value,list) else []


def module_of(p: dict):
    """The module a stored practice record names, or None when it is unknown.

    The store is owner-editable, so ``p['module_id']`` can be a value that is not a
    known module id (or not a string at all). Indexing BY_ID with it raised a raw
    KeyError, which the route reported as an unlabelled server error instead of the
    curriculum-changed refusal this path already uses.
    """
    mid=p.get('module_id') if isinstance(p,dict) else None
    return BY_ID.get(mid) if isinstance(mid,str) else None


def help_task(tx,d):
    fields(d,{'practice_id','level'},{'practice_id','level'})
    p=tx.get(d['practice_id'],'practice');level=choice(d['level'],'help',['hint','solution'])
    require(p.get('status')=='awaiting_attempt','practice_closed','Start another task; this attempt is already recorded.',409)
    module=module_of(p)
    require(module is not None,'curriculum_changed','This practice record names an unknown module; withdraw it and start a new task.',409)
    require(p.get('module_hash')==digest(module),'curriculum_changed','Curriculum changed; withdraw this task and start a new one.',409)
    recorded=assistance_list(p)
    if level not in recorded:recorded.append(level)
    p['assistance']=recorded
    tx.update(p['id'],p)
    value=module['hints'][0] if level=='hint' else problem(p['module_id'],p['seed'])['solution']
    return tx.record('practice_help',{'practice_id':p['id'],'level':level,'content':value,'assistance_recorded':True})


def module_access(tx,d):
    fields(d,{'module_id','kind'},{'module_id','kind'});mid=choice(d['module_id'],'module',list(BY_ID));kind=choice(d['kind'],'material',['lesson','worked_example'])
    for p in tx.list('practice'):
        if p.get('module_id')==mid and p.get('status')=='awaiting_attempt':
            recorded=assistance_list(p)
            if kind not in recorded:recorded.append(kind);p['assistance']=recorded;tx.update(p['id'],p)
    return tx.record('module_access',{'module_id':mid,'material':kind,'content':BY_ID[mid][kind],'note':'Access during an open practice is recorded as assistance.'})


def answer(tx,d):
    fields(d,{'practice_id','answer','reasoning','confidence','external_assistance'},{'practice_id','answer','reasoning','confidence','external_assistance'})
    p=tx.get(d['practice_id'],'practice');require(p.get('status')=='awaiting_attempt','practice_closed','This task already has an outcome.',409)
    module=module_of(p)
    require(module is not None,'curriculum_changed','This practice record names an unknown module; withdraw it and start a new task.',409)
    require(p.get('module_hash')==digest(module),'curriculum_changed','Curriculum changed; withdraw this task and start a new one.',409)
    require(isinstance(p.get('seed'),int),'curriculum_changed','This practice record has no usable seed; withdraw it and start a new task.',409)
    confidence=integer(d['confidence'],'confidence',0,100);assist=choice(d['external_assistance'],'external assistance',['none declared','used'])
    reasoning=text(d['reasoning'],'reasoning',10000,5);q=problem(p['module_id'],p['seed'])
    assistance=assistance_list(p)
    if q['type']=='number':
        raw=text(d['answer'],'answer',100)
        import re
        require(re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:/[+-]?\d+)?',raw) is not None,'invalid_number','Enter a finite decimal or integer fraction; do not enter code.')
        try:value=float(Fraction(raw))
        except (ValueError,ZeroDivisionError,OverflowError):raise StudioError('invalid_number','Enter a finite decimal or nonzero-denominator fraction.')
        require(math.isfinite(value),'invalid_number','The answer must be finite.')
        correct=abs(value-q['answer'])<=q['tolerance']
    else:
        value=integer(d['answer'],'selected option',0,len(q['options'])-1);correct=value==q['answer']
    assisted=bool(assistance) or assist!='none declared'
    prior=[r for r in tx.list('practice_outcome') if r['module_id']==p['module_id']]
    streak=0
    for old in reversed(prior):
        if old.get('correct') and not old.get('assisted'):streak+=1
        else:break
    delay=SPACING_DAYS[min(streak,len(SPACING_DAYS)-1)] if correct and not assisted else 1
    diagnostic='Correct limited check; review the reasoning yourself.' if correct else 'Incorrect limited check: compare the first diverging operation or distinction with the worked solution.'
    if not correct and confidence>=80:diagnostic+=' High declared confidence was not matched by this answer; revisit the assumption before repeating.'
    p['status']='answered';tx.update(p['id'],p)
    return tx.record('practice_outcome',{'practice_id':p['id'],'module_id':p.get('module_id'),'module_hash':p['module_hash'],'answer':d['answer'],'reasoning':reasoning,'confidence':confidence,'correct':correct,'assisted':assisted,'assistance':assistance,'external_assistance':assist,'expected':q['answer'],'solution':q['solution'],'diagnostic':diagnostic,'review_due':(datetime.now(timezone.utc)+timedelta(days=delay)).isoformat(),'score_scope':'Only the numerical/choice answer was checked. Reasoning correctness and independent conditions are not verified.'})


def withdraw(tx,d):
    fields(d,{'practice_id','reason'},{'practice_id','reason'});p=tx.get(d['practice_id'],'practice')
    require(p.get('status')=='awaiting_attempt','practice_closed','The task is already closed.',409)
    p.update(status='withdrawn',withdrawal_reason=text(d['reason'],'reason',2000));return tx.update(p['id'],p)


def transfer_review(tx,d):
    fields(d,{'module_id','task','answer','reviewer','rubric','score','assistance','rationale'},{'module_id','task','answer','reviewer','rubric','score','assistance','rationale'})
    mid=choice(d['module_id'],'module',list(BY_ID))
    return tx.record('transfer_review',{'module_id':mid,'task':text(d['task'],'unseen task',12000),'answer':text(d['answer'],'answer',24000),'reviewer':text(d['reviewer'],'reviewer',300),'rubric':text(d['rubric'],'rubric',8000),'score':integer(d['score'],'score',0,4),'assistance':choice(d['assistance'],'assistance',['none declared','hint','worked example','model assisted']),'rationale':text(d['rationale'],'evidence-based rationale',12000),'authority':'Operator-entered human review; reviewer identity, novelty of task and assessment conditions are not independently verified.'})


def portfolio(tx) -> dict:
    """Read-only, single-operator rollup; never transfers assessment authority.

    Derived from current project records, so erasing a project removes its
    contribution. Inert imported records never count. Only module/condition
    summaries leave this endpoint; no question, answer or reasoning is returned.
    """
    totals={m['id']:{'module_id':m['id'],'title':m['title'],'attempts':0,'unassisted_correct_checks':0,'assisted_checks':0,'incorrect_checks':0,'stale_curriculum_checks':0,'days':set(),'projects':set(),'latest_at':None} for m in MODULES}
    for raw in tx.c.execute("SELECT project_id,body FROM records WHERE kind='practice_outcome' ORDER BY rowid"):
        pid,body=raw
        try: outcome=json.loads(body)
        except ValueError: continue
        if not isinstance(outcome,dict): continue
        mid=outcome.get('module_id');stamp=outcome.get('created_at')
        if mid not in totals:continue
        if not isinstance(stamp,str): continue
        row=totals[mid];row['attempts']+=1;row['projects'].add(pid);row['latest_at']=stamp
        if outcome.get('assisted'):row['assisted_checks']+=1
        if outcome.get('correct') is False:row['incorrect_checks']+=1
        if outcome.get('module_hash')!=digest(BY_ID[mid]):row['stale_curriculum_checks']+=1;continue
        if outcome.get('correct') is True and not outcome.get('assisted'):
            row['unassisted_correct_checks']+=1;row['days'].add(stamp[:10])
    result=[]
    for row in totals.values():
        row['days_observed']=len(row.pop('days'));row['project_count']=len(row.pop('projects'));result.append(row)
    return {'modules':result,'scope':'Single-operator, across all retained projects (including archived). Computed on read; erasure removes contributions. Imported archives and model work confer no practice credit.','notice':'These are limited answer-key observations, not general ability or certified mastery. Prerequisites in a new project still require a local check or an explicitly documented override after reviewing prior evidence.'}
