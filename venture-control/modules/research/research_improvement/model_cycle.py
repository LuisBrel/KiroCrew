#!/usr/bin/env python3
"""One bounded model experiment invoked by an owner/native task, not a scheduler.

The tiny worker is bundled here with its upstream provenance. This module pins the worker,
predeclares a matched comparison, selects on development data only, and produces
local evidence plus publication proposals. It neither promotes nor changes Core.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WORKER_PATH = 'backends/tiny_context.py'


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def json_file(path, limit=8*1024*1024):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError('Expected a regular non-symlink file')
    with path.open('rb') as f: raw = f.read(limit+1)
    if len(raw)>limit: raise ValueError('File exceeds read budget')
    return json.loads(raw)


def write_json(path, value):
    with Path(path).open('xb') as f:
        raw=encode(value); f.write(raw); f.flush(); os.fsync(f.fileno())
    return digest(raw)


def plan():
    # Fixed BEFORE training. This is a mechanism experiment, not an optimization
    # service or evidence that these settings are suitable for real customers.
    return {
        'schema':'venture.model-study.v1', 'track':'model-weights',
        'experiment':'tiny-context-lm-replay-adaptation-v1',
        'hypothesis':'Balanced continuation improves modular-next-token accuracy without losing echo-task retention.',
        'data':'original-synthetic-two-rule-sequences', 'data_seed':404,
        'seeds':[7,11,19], 'candidate_lrs':[0.003,0.01],
        'baseline_steps':120, 'candidate_steps':240, 'baseline_lr':0.005,
        'selection_metric':'mean-development-task1-accuracy',
        'minimum_mean_target_gain':0.02, 'maximum_per_seed_retention_loss':0.03,
        'worker_seconds':60, 'total_seconds':300,
        'heldout_policy':'evaluate-only-baseline-and-development-finalist-once',
        'promotion':'never-automatic; independent-native-review-required',
        'classification':'synthetic-no-private-data', 'local_only':True,
        'scope_notice':'Tiny MLP next-token experiment, not a pretrained LLM or RSI reproduction.',
    }


def make_data(root, seed=404):
    rng=random.Random(seed); seen=set(); files={}
    # Families: 0 echoes last symbol; 1 adds last two symbols modulo vocabulary.
    # The data generator implements these rules; the inference model does not.
    for name, split, counts in [('base','train',(1024,128)),('adapt','train',(512,512)),
                                ('dev','development',(256,256)),('test','heldout',(256,256))]:
        rows=[]
        for task,count in enumerate(counts):
            for _ in range(count):
                while True:
                    tokens=[rng.randrange(16) for _ in range(4)]
                    ident=digest(encode({'tokens':tokens,'task':task}))
                    if ident not in seen: seen.add(ident); break
                label=tokens[-1] if task==0 else (tokens[-1]+tokens[-2])%16
                rows.append({'id':ident,'tokens':tokens,'task':task,'label':label})
        rng.shuffle(rows)
        value={'schema':'venture.synthetic-sequences.v1','split':split,
               'provenance':'generated-synthetic-no-personal-data','examples':rows}
        relative=name+'.json'; sha=write_json(root/relative,value)
        files[name]={'path':relative,'sha256':sha,'n':len(rows),'split':split}
    return files


def check_splits(root, inventory):
    seen=set()
    for spec in inventory.values():
        raw=(root/spec['path']).read_bytes()
        if digest(raw)!=spec['sha256']:raise ValueError('Dataset drift')
        data=json.loads(raw)
        if data['split']!=spec['split']:raise ValueError('Split substitution')
        for row in data['examples']:
            if row['id'] in seen:raise ValueError('Cross-split duplicate or leakage')
            seen.add(row['id'])


def checkpoint_ref(root, name):
    if (root/name/'.incomplete').exists(): raise ValueError('Checkpoint job is incomplete')
    raw=(root/name/'checkpoint.json').read_bytes()
    return {'path':name,'sha256':digest(raw)}


def invoke(worker, worker_sha, root, output, data, *, operation, seed, base=None, mode='scratch', steps=0, lr=0.005, seconds=60, observer=None):
    if digest(worker.read_bytes())!=worker_sha:raise ValueError('Worker source changed')
    args=[sys.executable,'-I','-B',str(worker),operation,'--root',str(root),'--output',output,
          '--data',data['path'],'--data-sha',data['sha256'],'--seed',str(seed),
          '--steps',str(steps),'--lr',str(lr),'--mode',mode,'--seconds',str(seconds)]
    if base: args+=['--base',base['path'],'--base-sha',base['sha256']]
    # No copied AWS/model/GitHub credentials. This is an environment reduction,
    # not OS isolation: production workers still need native sandbox admission.
    env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','LD_LIBRARY_PATH') if k in os.environ}
    env.update(HOME=str(root/'.home'), PYTHONDONTWRITEBYTECODE='1',
               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
               HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    log=root/(output+'.log')
    with log.open('xb') as stream:
        proc=subprocess.Popen(args,cwd=root,env=env,stdout=stream,stderr=subprocess.STDOUT,
                              start_new_session=os.name=='posix')
        observing = False
        try:
            if observer is None:
                code=proc.wait(timeout=seconds+10)
            else:
                observer.start(output, proc.pid); observing=True
                deadline=time.monotonic()+seconds+10
                while True:
                    observer.tick()
                    code=proc.poll()
                    if code is not None: break
                    if time.monotonic()>deadline: raise TimeoutError('External process deadline exceeded')
                    time.sleep(observer.interval)
        except BaseException:
            try:
                if os.name=='posix': os.killpg(proc.pid,signal.SIGKILL)
                elif proc.poll() is None: proc.kill()
            except ProcessLookupError: pass
            proc.wait()
            if observing: observer.finish(output, 'failed')
            raise
        else:
            if observing: observer.finish(output, 'completed' if code==0 else 'failed')
    if code:raise RuntimeError(f'Worker {output} failed; see its retained log')
    if digest(worker.read_bytes())!=worker_sha:raise ValueError('Worker changed during execution')
    if (root/output/'.incomplete').exists():raise ValueError('Worker did not finish')
    result=json_file(root/output/'result.json')
    if result['worker_source_sha256']!=worker_sha or result['data_sha256']!=data['sha256']:
        raise ValueError('Result lineage mismatch')
    return result


def select_candidate(development, criteria):
    """Accept only dev records; this function receives no held-out measurements."""
    if not development:raise ValueError('No development candidates')
    seeds=criteria['seeds']; ranks=[]
    for candidate in development:
        rows=candidate['paired']
        if [x['seed'] for x in rows]!=seeds:raise ValueError('Unmatched candidate seed set')
        gains=[];losses=[]
        for r in rows:
            for key in ('baseline','candidate'):
                if r[key]['data_split']!='development':raise ValueError('Heldout data cannot select candidates')
                for family in ('0','1'):
                    accuracy=r[key]['metrics'][family]['accuracy']
                    if type(accuracy) not in (int,float) or not math.isfinite(accuracy) or not 0<=accuracy<=1:
                        raise ValueError('Invalid score')
                if r[key]['seed']!=r['seed']:raise ValueError('Seed mismatch')
            if r['baseline']['data_sha256']!=r['candidate']['data_sha256']:
                raise ValueError('Candidate evaluated on different development data')
            gains.append(r['candidate']['metrics']['1']['accuracy']-r['baseline']['metrics']['1']['accuracy'])
            losses.append(r['baseline']['metrics']['0']['accuracy']-r['candidate']['metrics']['0']['accuracy'])
        eligible=(statistics.mean(gains)>=criteria['minimum_mean_target_gain'] and
                  max(losses)<=criteria['maximum_per_seed_retention_loss'])
        ranks.append({'id':candidate['id'],'mean_target_gain':statistics.mean(gains),
                      'max_retention_loss':max(losses),'eligible':eligible})
    choices=[r for r in ranks if r['eligible']]
    # Deterministic tie-break by identifier; no test data involved.
    best=sorted(choices,key=lambda x:(-x['mean_target_gain'],x['id']))[0]['id'] if choices else None
    return {'selected':best,'ranking':ranks,'basis':'development-only','promotion_authorized':False}


def holdout_summary(pairs, criteria):
    gains=[];losses=[]
    for r in pairs:
        a,b=r['baseline'],r['candidate']
        if a['data_split']!='heldout' or b['data_split']!='heldout' or a['data_sha256']!=b['data_sha256']:
            raise ValueError('Heldout identity mismatch')
        gains.append(b['metrics']['1']['accuracy']-a['metrics']['1']['accuracy'])
        losses.append(a['metrics']['0']['accuracy']-b['metrics']['0']['accuracy'])
    passed=statistics.mean(gains)>=criteria['minimum_mean_target_gain'] and max(losses)<=criteria['maximum_per_seed_retention_loss']
    return {'status':'eligible-for-independent-review' if passed else 'rejected-by-fixed-gates',
            'target_accuracy_gain_by_seed':gains,'mean_target_accuracy_gain':statistics.mean(gains),
            'gain_sample_sd':statistics.stdev(gains) if len(gains)>1 else None,
            'retention_loss_by_seed':losses,'promotion_authorized':False,
            'statistical_claim':'descriptive paired seeds only; no population significance or universal transfer claim'}


class PauseStudy(Exception):
    pass


def run(worker_root, output_root, expected_worker_sha, *, resume=False, max_jobs=3, observer=None):
    worker=Path(worker_root).expanduser().absolute()/WORKER_PATH
    if worker.resolve(strict=True)!=worker or digest(worker.read_bytes())!=expected_worker_sha:
        raise ValueError('Model worker source does not match reviewed lock')
    root=Path(output_root).expanduser().absolute()
    if root.resolve()!=root:raise ValueError('Output path redirects through a symlink')
    if type(max_jobs) is not int or not 1 <= max_jobs <= 32: raise ValueError('Invalid per-invocation job cap')
    study=plan()
    study.update(worker_sha256=expected_worker_sha, broker_sha256=digest(Path(__file__).read_bytes()))
    if resume:
        if json_file(root/'plan.json') != study: raise ValueError('Cannot resume a different plan or implementation')
        data=json_file(root/'data-manifest.json')
    else:
        root.mkdir(parents=True,exist_ok=False); (root/'.incomplete').write_text('Experiment incomplete\n')
        write_json(root/'plan.json',study)
        data=make_data(root,study['data_seed']); write_json(root/'data-manifest.json',data)
    check_splits(root,data)
    plan_sha=digest(encode(study)); completed=[0]; elapsed=[0.0]
    def job(name, key, **kw):
        specification={'worker_sha256':expected_worker_sha,'data':data[key],**kw}
        request_path=root/(name+'.request.json')
        if request_path.exists():
            if json_file(request_path)!=specification: raise ValueError('Job request changed at resume')
            if (root/name/'.incomplete').exists() or not (root/name/'result.json').is_file():
                raise ValueError('Interrupted/failed job requires owner inspection; not silently retried')
            result=json_file(root/name/'result.json')
            evidence=json_file(root/(name+'.receipt.json'))
            allowed={'result.json','model.safetensors','checkpoint.json'} if kw['operation']=='train' else {'result.json'}
            if set(evidence)!= {'files','supervisor_seconds','native_receipt'} or set(evidence['files'])!=allowed or evidence['native_receipt'] is not False:
                raise ValueError('Invalid retained job receipt')
            used=evidence['supervisor_seconds']
            if type(used) not in (int,float) or not math.isfinite(used) or not 0 <= used <= study['worker_seconds']+15:
                raise ValueError('Invalid retained runtime')
            for relative, expected in evidence['files'].items():
                file=root/name/relative
                if file.resolve(strict=True)!=file or not file.is_file() or file.stat().st_size>8*1024*1024 or digest(file.read_bytes())!=expected:
                    raise ValueError('Completed job evidence drift')
            if result.get('worker_source_sha256')!=expected_worker_sha or result.get('data_sha256')!=data[key]['sha256']:
                raise ValueError('Retained result lineage mismatch')
            elapsed[0]+=evidence['supervisor_seconds']
            if elapsed[0]>study['total_seconds']: raise TimeoutError('Retained execution exceeded total budget')
            return result
        if completed[0]>=max_jobs: raise PauseStudy('Cooperative batch complete; resume explicitly')
        if elapsed[0]+study['worker_seconds']+10>study['total_seconds']: raise TimeoutError('Remaining total budget cannot admit a full bounded worker')
        write_json(request_path,specification)
        tick=time.monotonic()
        result=invoke(worker,expected_worker_sha,root,name,data[key],seconds=study['worker_seconds'],**({} if observer is None else {'observer':observer}),**kw)
        used=time.monotonic()-tick; elapsed[0]+=used; completed[0]+=1
        hashes={f.name:digest(f.read_bytes()) for f in (root/name).iterdir() if f.is_file()}
        write_json(root/(name+'.receipt.json'),{'files':hashes,'supervisor_seconds':used,'native_receipt':False})
        return result
    baselines={}; base_dev={}; trains={}; evaluations={}; costs=[]
    for seed in study['seeds']:
        name=f'base-s{seed}'
        result=job(name,'base',operation='train',seed=seed,steps=study['baseline_steps'],lr=study['baseline_lr'])
        baselines[seed]=checkpoint_ref(root,name); costs.append(result['wall_seconds'])
        base_dev[seed]=job(name+'-dev','dev',operation='evaluate',seed=seed,base=baselines[seed])
    development=[]
    for index,lr in enumerate(study['candidate_lrs']):
        cid=f'candidate-{index}'; paired=[]
        for seed in study['seeds']:
            name=f'{cid}-s{seed}'
            result=job(name,'adapt',operation='train',mode='finetune',seed=seed,base=baselines[seed],steps=study['candidate_steps'],lr=lr)
            trains[name]=result; costs.append(result['wall_seconds'])
            ref=checkpoint_ref(root,name)
            ev=job(name+'-dev','dev',operation='evaluate',seed=seed,base=ref)
            evaluations[name]=ev
            paired.append({'seed':seed,'baseline':base_dev[seed],'candidate':ev})
        development.append({'id':cid,'lr':lr,'paired':paired})
    selection=select_candidate(development,study)
    # Freeze the selection before *any* held-out worker invocation.
    if (root/'selection.json').exists():
        if json_file(root/'selection.json')!=selection: raise ValueError('Frozen selection changed')
    else: write_json(root/'selection.json',selection)
    selection_sha=digest(encode(selection))
    pairs=[]
    if selection['selected']:
        for seed in study['seeds']:
            name=f"{selection['selected']}-s{seed}"
            baseline=job(f'base-s{seed}-heldout','test',operation='evaluate',seed=seed,base=baselines[seed])
            candidate=job(name+'-heldout','test',operation='evaluate',seed=seed,base=checkpoint_ref(root,name))
            pairs.append({'seed':seed,'baseline':baseline,'candidate':candidate,
                          'candidate_checkpoint':checkpoint_ref(root,name)})
    verdict=holdout_summary(pairs,study) if pairs else {'status':'no-development-finalist','promotion_authorized':False}
    # Verify frozen protocol, worker, datasets and selection have not changed.
    if digest((root/'plan.json').read_bytes())!=plan_sha or digest((root/'selection.json').read_bytes())!=selection_sha:
        raise ValueError('Protected study protocol/selection changed')
    if digest(worker.read_bytes())!=expected_worker_sha:raise ValueError('Evaluator/worker drift')
    check_splits(root,data)
    report={'schema':'venture.model-study-result.v1','study':study,'plan_sha256':plan_sha,
            'selection':selection,'selection_sha256':selection_sha,'datasets':data,
            'development':development,'heldout':pairs,'verdict':verdict,
            'worker_process_seconds_including_startup':elapsed[0],'training_worker_seconds':sum(costs),
            'classification':'synthetic-no-private-data','native_artifact':None,'native_task_id':None,
            'source_only_host_integration':True,'model_weights_updated':True,
            'protected_holdout_boundary':'phase-and-split separation in cooperative local code; NOT OS-enforced secret storage',
            'not_demonstrated':['pretrained foundation-model adaptation','novel architecture discovery',
                                'recursive optimizer improvement','live agent improvement','native publication','production promotion']}
    if (root/'report.json').exists():
        if json_file(root/'report.json')!=report: raise ValueError('Final report differs on resume')
    else: write_json(root/'report.json',report)
    (root/'.incomplete').unlink(missing_ok=True)
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker-root',type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--resume',action='store_true'); p.add_argument('--max-jobs',type=int,default=3)
    a=p.parse_args()
    if not a.execute:
        print(json.dumps({'status':'preview-only','plan':plan()},indent=2));return 0
    raise ValueError('Use managed_cycle.py for execution with an external managed storage root; raw --execute is retired')


if __name__=='__main__':raise SystemExit(main())
