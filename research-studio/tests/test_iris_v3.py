import asyncio,importlib.util,json,hashlib
from pathlib import Path
import pytest
from backend.execution import iris,ROOT
spec=importlib.util.spec_from_file_location('iris_test_worker',ROOT/'tools/iris_worker.py');worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)

@pytest.mark.asyncio
async def test_actual_empirical_study_reproduces_and_preserves_boundaries():
    inputs={'seeds':[11,42,1936],'test_per_class':15}
    a=await iris(inputs);b=await iris(inputs)
    assert a['output']==b['output'] and a['synthetic'] is False
    assert a['output']['summary']['mean_accuracy']>.8
    for s in a['output']['splits']:
        assert not set(s['test_ids'])&set(s['train_ids'])
        assert len(s['test_ids'])==45 and len(s['train_ids'])==105
        assert sum(map(sum,s['confusion']))==45
        assert s['majority_accuracy']==1/3


def test_preprocessing_uses_only_training_measurements():
    data=worker.load_data(ROOT/'examples/iris-study/data/iris.csv');r=worker.evaluate(data,42,15)
    import statistics
    train=[x for x in data if x[0] in r['train_ids']]
    assert r['training_means']==[statistics.mean(x[1][i] for x in train) for i in range(4)]
    changed=[(rid,[10000.0]*4,label) if rid in r['test_ids'] else (rid,x,label) for rid,x,label in data]
    alt=worker.evaluate(changed,42,15)
    assert alt['training_means']==r['training_means'] and alt['training_scales']==r['training_scales']

@pytest.mark.parametrize('value',[{'seeds':[1,1],'test_per_class':15},{'seeds':[True],'test_per_class':15},{'seeds':[1],'test_per_class':50},{'seeds':[],'test_per_class':15},{'seeds':[1],'test_per_class':15,'code':'evil'}])
def test_invalid_study_inputs(value):
    with pytest.raises(ValueError):worker.validate_spec(value)


def test_dataset_transport_provenance_and_hash():
    data=ROOT/'examples/iris-study/data';meta=json.loads((data/'provenance.json').read_text())
    assert meta['sha256']==hashlib.sha256((data/'iris.csv').read_bytes()).hexdigest()
    assert meta['license']=='CC BY 4.0' and meta['transport_version']
