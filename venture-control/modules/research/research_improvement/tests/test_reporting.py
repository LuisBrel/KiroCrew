"""Reports must use sealed evidence, never invented native artifact versions."""
import json,sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
# storage.py needs POSIX fcntl locks (README: Windows is unsupported); skip, do not error.
pytest.importorskip("fcntl", reason="research_improvement storage requires POSIX fcntl locks")
from storage import Store,StorageError,atomic,read
from reporting import build,export_report

@pytest.fixture
def store(tmp_path):
    src=tmp_path/'src';src.mkdir()
    s=Store.initialize(tmp_path/'data',[src],max_bytes=30*1024**2,max_run_bytes=2*1024**2,min_free_bytes=0)
    with s.session('example',{'intent':'test'}) as data:
        data.mkdir()
        (data/'report.json').write_text(json.dumps({'plan_sha256':'a'*64,'verdict':{'status':'eligible-for-independent-review'},'development':[],'heldout':[]}))
        atomic(s.run_root('example')/'telemetry'/'fixture.summary.json',{'samples':2,'owned_cpu_seconds_lower_bound':.1,'sampled_peak_owned_rss_bytes_sum':100,'gpu_status':'unavailable'})
    s.seal('example')
    return s

def test_source_report_and_telemetry_are_bound_to_export(store):
    text,csv,result=build(store,'example')
    assert 'unavailable' in text and 'Not a live dashboard' in text
    assert result['native_artifact'] is None
    assert result['telemetry_rows'][0][2:4]==[.1,100]
    assert 'script src=' not in text and 'http://' not in text
    out=export_report(store,'example')
    assert Path(out['html']).is_relative_to(store.root) and out['native_saved'] is False
    p=read(store.run_root('example')/'exports/artifact-proposal.json')
    assert p['native_slug'] is p['native_version'] is None and p['saved'] is False

@pytest.mark.parametrize('target',['data/report.json','telemetry/fixture.summary.json','timeline.json','manifest.json','record.json'])
def test_changed_evidence_blocks_export(store,target):
    p=store.run_root('example')/target;v=read(p)
    if target=='timeline.json':v[0]['event']='changed'
    elif target=='manifest.json':v['sealed_at']+=1
    elif target=='record.json':v['scope']={'different':True}
    elif target=='data/report.json':v['verdict']['status']='PROMOTED'
    else:v['samples']=999
    atomic(p,v)
    with pytest.raises(StorageError):build(store,'example')

def test_extra_telemetry_is_not_silently_included(store):
    atomic(store.run_root('example')/'telemetry'/'added.summary.json',{})
    with pytest.raises(StorageError):build(store,'example')

def test_later_retention_event_keeps_valid_sealed_prefix(store):
    store.event('example','report-requested')
    assert build(store,'example')[2]['native_artifact'] is None
