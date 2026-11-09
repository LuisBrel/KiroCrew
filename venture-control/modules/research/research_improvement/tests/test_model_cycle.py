"""Study selection and evidence boundaries; no remote services."""
import copy
import importlib.util
import json
from pathlib import Path
import pytest

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('model_cycle_tests',ROOT/'model_cycle.py')
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)


def candidates():
    p=M.plan();rows=[]
    for seed in p['seeds']:
        baseline={'data_split':'development','seed':seed,'data_sha256':'a'*64,
                  'metrics':{'0':{'accuracy':1.0},'1':{'accuracy':0.2}}}
        good=copy.deepcopy(baseline);good['metrics']['1']['accuracy']=0.4
        rows.append({'seed':seed,'baseline':baseline,'candidate':good})
    return [{'id':'good','paired':rows}]


def test_improvement_only_recommends_review():
    result=M.select_candidate(candidates(),M.plan())
    assert result['selected']=='good' and result['promotion_authorized'] is False


def test_no_cherry_picking_on_heldout():
    c=candidates();c[0]['paired'][0]['candidate']['data_split']='heldout'
    with pytest.raises(ValueError):M.select_candidate(c,M.plan())


def test_retention_failure_vetoes_target_gain():
    c=candidates();c[0]['paired'][1]['candidate']['metrics']['0']['accuracy']=0.8
    assert M.select_candidate(c,M.plan())['selected'] is None


@pytest.mark.parametrize('mutation',[
 lambda c:c[0]['paired'].pop(),lambda c:c[0]['paired'][0]['candidate'].update(seed=100),
 lambda c:c[0]['paired'][0]['candidate'].update(data_sha256='b'*64),
 lambda c:c[0]['paired'][0]['candidate']['metrics']['1'].update(accuracy=float('nan')),
 lambda c:c[0]['paired'][0]['candidate']['metrics']['1'].update(accuracy=True),
])
def test_invalid_comparisons_rejected(mutation):
    c=candidates();mutation(c)
    with pytest.raises(ValueError):M.select_candidate(c,M.plan())


def test_data_splits_unique_and_pinned(tmp_path):
    inventory=M.make_data(tmp_path)
    M.check_splits(tmp_path,inventory)
    p=tmp_path/'test.json';v=json.loads(p.read_text());v['examples'][0]['label']=9;p.write_text(json.dumps(v))
    with pytest.raises(ValueError):M.check_splits(tmp_path,inventory)


def test_duplicate_examples_across_splits_rejected(tmp_path):
    inv=M.make_data(tmp_path)
    base=json.loads((tmp_path/'base.json').read_text());t=json.loads((tmp_path/'test.json').read_text())
    t['examples'][0]=base['examples'][0];raw=M.encode(t);(tmp_path/'test.json').write_bytes(raw)
    inv['test']['sha256']=M.digest(raw)
    with pytest.raises(ValueError):M.check_splits(tmp_path,inv)


def test_incomplete_checkpoint_is_not_consumable(tmp_path):
    (tmp_path/'base').mkdir();(tmp_path/'base/.incomplete').write_text('x')
    with pytest.raises(ValueError):M.checkpoint_ref(tmp_path,'base')


def test_holdout_does_not_override_failed_gates():
    rows=candidates()[0]['paired']
    for r in rows:
        for key in ('baseline','candidate'):r[key]['data_split']='heldout'
    rows[0]['candidate']['metrics']['0']['accuracy']=0.7
    result=M.holdout_summary(rows,M.plan())
    assert result['status']=='rejected-by-fixed-gates' and result['promotion_authorized'] is False


def test_worker_lock_matches_local_source():
    # Source-only metadata; host admission is a different check.
    lock=json.loads((ROOT/'worker.lock.json').read_text())
    assert lock['repository']=='nibelung-vault/kirocrew_apps'
    assert lock['upstream']['repository']=='nibelung-vault/neural-rule-packing-lab'
    assert len(lock['worker_sha256'])==64 and lock['runtime_admitted'] is False


def test_worker_env_does_not_inherit_credentials(tmp_path,monkeypatch):
    worker=tmp_path/'worker.py';worker.write_text('# trusted fixture')
    seen={}
    class Fake:
        def __init__(self,args,**kw):seen.update(args=args,**kw)
        def wait(self,**kw):return 1
    monkeypatch.setenv('AWS_SECRET_ACCESS_KEY','synthetic-do-not-forward')
    monkeypatch.setenv('HF_TOKEN','synthetic-do-not-forward')
    monkeypatch.setattr(M.subprocess,'Popen',Fake)
    with pytest.raises(RuntimeError):
        M.invoke(worker,M.digest(worker.read_bytes()),tmp_path,'failed',{'path':'test.json','sha256':'a'*64},operation='train',seed=7)
    assert 'AWS_SECRET_ACCESS_KEY' not in seen['env'] and 'HF_TOKEN' not in seen['env']
    assert seen['args'][1:3]==['-I','-B']
    assert 'shell' not in seen


def test_resume_rejects_tampered_receipt_paths_before_reading_them(tmp_path,monkeypatch):
    worker_root=tmp_path/'lab';w=worker_root/M.WORKER_PATH;w.parent.mkdir(parents=True);w.write_text('# fixture worker')
    sha=M.digest(w.read_bytes());out=tmp_path/'run'
    def fake(worker,worker_sha,root,output,data,**kw):
        folder=root/output;folder.mkdir()
        (folder/'checkpoint.json').write_text('{}');(folder/'model.safetensors').write_bytes(b'fixture')
        result={'wall_seconds':.1,'worker_source_sha256':worker_sha,'data_sha256':data['sha256']}
        M.write_json(folder/'result.json',result)
        return result
    monkeypatch.setattr(M,'invoke',fake)
    with pytest.raises(M.PauseStudy):M.run(worker_root,out,sha,max_jobs=1)
    receipt=out/'base-s7.receipt.json';r=json.loads(receipt.read_text());r['files']['../private']='a'*64;receipt.write_text(json.dumps(r))
    with pytest.raises(ValueError,match='receipt'):M.run(worker_root,out,sha,resume=True,max_jobs=1)


def test_resume_requires_same_protocol_and_worker(tmp_path):
    root=tmp_path/'lab';w=root/M.WORKER_PATH;w.parent.mkdir(parents=True);w.write_text('# fixed')
    with pytest.raises(ValueError,match='source'):
        M.run(root,tmp_path/'out','0'*64)
    assert not (tmp_path/'out').exists()
