"""Trusted tiny-model CPU worker tests; no pretrained download or host mutation."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import pytest

ROOT=Path(__file__).parents[1]
P=ROOT/'backends/tiny_context.py'
spec=importlib.util.spec_from_file_location('tiny_worker_tests',P)
W=importlib.util.module_from_spec(spec);spec.loader.exec_module(W)


def ds(split='train'):
    rows=[]
    for i in range(40):
        tokens=[i//16,i%16,(i*3)%16,(i*7)%16];task=i%2
        rows.append({'tokens':tokens,'task':task,'label':tokens[-1],
                     'id':W.sha(W.encode({'tokens':tokens,'task':task}))})
    return {'schema':'venture.synthetic-sequences.v1','split':split,
            'provenance':'generated-synthetic-no-personal-data','examples':rows}


def file(tmp_path,value):
    raw=W.encode(value);(tmp_path/'data.json').write_bytes(raw)
    return W.sha(raw)


def test_data_identity_and_training_split(tmp_path):
    h=file(tmp_path,ds())
    assert len(W.dataset(tmp_path,'data.json',h,{'train'})['examples'])==40
    with pytest.raises(ValueError):W.dataset(tmp_path,'data.json',h,{'heldout'})


@pytest.mark.parametrize('mutate',[
    lambda d:d.update(schema='unknown'),lambda d:d.update(split='heldout'),
    lambda d:d.update(extra=True),lambda d:d.update(provenance='private-customer'),
    lambda d:d['examples'][0].update(tokens=[0,1,2,False]),
    lambda d:d['examples'][0].update(tokens=[1,2,3,16]),
    lambda d:d['examples'][0].update(task=True),
    lambda d:d['examples'][0].update(label=-1),
    lambda d:d['examples'][0].update(id='incorrect'),
    lambda d:d['examples'].append(d['examples'][0]),
    lambda d:d.update(examples=[]),
])
def test_malformed_data_fails_before_model_loading(tmp_path,mutate):
    value=ds();mutate(value);h=file(tmp_path,value)
    with pytest.raises(ValueError):W.dataset(tmp_path,'data.json',h,{'train'})


@pytest.mark.parametrize('path',['../secret','/tmp/secret','a//b','./file','a\\b',''])
def test_path_scope(tmp_path,path):
    with pytest.raises(ValueError):W.bounded(tmp_path,path)


def test_hash_mismatch(tmp_path):
    file(tmp_path,ds())
    with pytest.raises(ValueError):W.pinned(tmp_path,'data.json','0'*64)


def test_symlink_refused(tmp_path):
    (tmp_path/'actual').write_text('data')
    try:(tmp_path/'link').symlink_to(tmp_path/'actual')
    except OSError as exc:
        if getattr(exc,'winerror',None)==1314:pytest.skip('this Windows account cannot create symlinks (WinError 1314)')
        raise
    with pytest.raises(ValueError):W.bounded(tmp_path,'link')


def test_fresh_outputs_no_overwrite(tmp_path):
    W.create_output(tmp_path,'candidate')
    with pytest.raises(FileExistsError):W.create_output(tmp_path,'candidate')
    with pytest.raises(ValueError):W.create_output(tmp_path,'../candidate')


def test_actual_training_checkpoint_reload_and_finetuning(tmp_path):
    pytest.importorskip('torch',reason='the reference worker trains a real PyTorch model')
    h=file(tmp_path,ds())
    args=['train','--root',str(tmp_path),'--output','base','--data','data.json','--data-sha',h,'--steps','4','--seed','11']
    assert W.main(args)==0
    ref=W.sha((tmp_path/'base/checkpoint.json').read_bytes())
    original=(tmp_path/'base/model.safetensors').read_bytes()
    result=json.loads((tmp_path/'base/result.json').read_text())
    assert result['reload_max_abs_logit_error']==0 and result['mode']=='scratch'
    assert result['native_run_id'] is None
    args=['train','--root',str(tmp_path),'--output','candidate','--data','data.json','--data-sha',h,
          '--steps','4','--seed','11','--mode','finetune','--base','base','--base-sha',ref]
    assert W.main(args)==0
    assert original==(tmp_path/'base/model.safetensors').read_bytes()
    assert original!=(tmp_path/'candidate/model.safetensors').read_bytes()
    assert json.loads((tmp_path/'candidate/result.json').read_text())['base_checkpoint_sha256']==ref
    assert not (tmp_path/'candidate/.incomplete').exists()


def test_cannot_train_against_heldout(tmp_path):
    h=file(tmp_path,ds('heldout'))
    with pytest.raises(ValueError):
        W.main(['train','--root',str(tmp_path),'--output','bad','--data','data.json','--data-sha',h,'--steps','1'])
    assert not (tmp_path/'bad').exists()


@pytest.mark.parametrize('option,value',[('--steps','1001'),('--lr','nan'),('--lr','0.2'),('--seed','-1'),('--seconds','0')])
def test_fixed_limits_before_output(tmp_path,option,value):
    h=file(tmp_path,ds())
    with pytest.raises(ValueError):
        W.main(['train','--root',str(tmp_path),'--output','bad','--data','data.json','--data-sha',h,option,value])
    assert not (tmp_path/'bad').exists()


def test_incomplete_base_stops_before_any_new_job(tmp_path):
    h=file(tmp_path,ds());(tmp_path/'base').mkdir();(tmp_path/'base/.incomplete').write_text('interrupted')
    with pytest.raises(ValueError,match='incomplete'):
        W.main(['train','--root',str(tmp_path),'--output','new','--data','data.json','--data-sha',h,
                '--steps','1','--mode','finetune','--base','base','--base-sha','a'*64])
    assert not (tmp_path/'new').exists()
