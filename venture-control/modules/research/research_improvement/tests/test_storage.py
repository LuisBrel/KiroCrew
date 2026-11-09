"""External storage, quotas and two-phase cleanup against synthetic files only."""
import json,os,sys,time
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
# storage.py needs POSIX fcntl locks (README: Windows is unsupported); skip, do not error.
pytest.importorskip("fcntl", reason="research_improvement storage requires POSIX fcntl locks")
from storage import Store,StorageError,QuotaError,read,atomic,digest

@pytest.fixture
def store(tmp_path):
    src=tmp_path/'source';src.mkdir()
    return Store.initialize(tmp_path/'runtime',[src],max_bytes=20*1024**2,max_run_bytes=2*1024**2,min_free_bytes=0,grace_seconds=0)

def completed(s,rid='example'):
    with s.session(rid,{'purpose':'test'}) as data:
        data.mkdir();(data/'model.safetensors').write_bytes(b'model-kept');(data/'reject.safetensors').write_bytes(b'rejected-weight')
        (data/'report.json').write_text('{"evidence":"retain"}')
    return s.run_root(rid)/'data'

def test_outside_source_and_no_adoption(tmp_path):
    src=tmp_path/'source';src.mkdir()
    for bad in [src/'runtime',tmp_path]:
        with pytest.raises(StorageError):Store.initialize(bad,[src],max_bytes=10**7,max_run_bytes=10**6)
    existing=tmp_path/'existing';existing.mkdir();(existing/'user.txt').write_text('KEEP')
    with pytest.raises(StorageError):Store.initialize(existing,[src])
    assert (existing/'user.txt').read_text()=='KEEP'

def test_git_ancestor_rejected(tmp_path):
    src=tmp_path/'source';src.mkdir();other=tmp_path/'other';other.mkdir();(other/'.git').mkdir()
    with pytest.raises(StorageError):Store.initialize(other/'data',[src])

def test_invalid_limits_before_write(tmp_path):
    src=tmp_path/'src';src.mkdir()
    for value in (True,-1,'1'):
        with pytest.raises(StorageError):Store.initialize(tmp_path/'new',[src],max_bytes=value)
        assert not (tmp_path/'new').exists()

def test_quarantine_is_not_deletion_and_exact_purge_reclaims(store):
    data=completed(store);store.seal('example',reclaimable=['reject.safetensors'],pins=['model.safetensors'])
    plan=store.prune_plan('example',minimum_age_seconds=0)
    with pytest.raises(StorageError):store.quarantine(plan,'0'*64)
    result=store.quarantine(plan,plan['plan_sha256'])
    assert result['reclaimed_bytes']==0 and not (data/'reject.safetensors').exists()
    assert (data/'model.safetensors').read_bytes()==b'model-kept'
    q=store.root/'quarantine'/result['quarantine_id'];assert (q/'0').read_bytes()==b'rejected-weight'
    purge=store.purge_plan(result['quarantine_id'])
    with pytest.raises(StorageError):store.purge(purge,'0'*64)
    assert store.purge(purge,purge['plan_sha256'])['logical_bytes_deleted']==len(b'rejected-weight')
    assert not (q/'0').exists() and (q/'receipt.json').exists() and (data/'report.json').exists()
    with pytest.raises(StorageError):store.purge_plan(result['quarantine_id'])

def test_pins_and_scientific_records_never_pruned(store):
    completed(store)
    with pytest.raises(StorageError):store.seal('example',reclaimable=['model.safetensors'],pins=['model.safetensors'])
    with pytest.raises(StorageError):store.seal('example',reclaimable=['report.json'])
    store.seal('example',pins=['model.safetensors'])
    assert not store.prune_plan('example',minimum_age_seconds=0)['files']

def test_changed_file_or_plan_never_deleted(store):
    data=completed(store);store.seal('example',reclaimable=['reject.safetensors'])
    p=store.prune_plan('example',minimum_age_seconds=0)
    (data/'reject.safetensors').write_bytes(b'changed')
    with pytest.raises(StorageError):store.quarantine(p,p['plan_sha256'])
    assert (data/'reject.safetensors').exists()

def test_cannot_prune_live_or_paused_run(store):
    with store.session('active',{}) as data:
        data.mkdir();(data/'.incomplete').write_text('unfinished')
        with pytest.raises(StorageError):store.prune_plan('active')
        with pytest.raises(StorageError):store.recover('active')
    assert store.meta('active')['state']=='paused'
    with pytest.raises(StorageError):store.seal('active')

def test_scope_mismatch_resume_refused(store):
    with store.session('a',{'scope':'original'}) as d:d.mkdir();(d/'.incomplete').write_text('paused')
    with pytest.raises(StorageError):
        with store.session('a',{'scope':'changed'},resume=True):pass

def test_failed_run_retained_and_reservation_released(store):
    with pytest.raises(RuntimeError):
        with store.session('a',{}) as d:d.mkdir();(d/'failure.log').write_text('actual failure');raise RuntimeError('test')
    assert store.meta('a')['state']=='failed'
    assert read(store.root/'reservations.json')=={}
    assert (store.run_root('a')/'data/failure.log').exists()

def test_quota_excess_is_a_blocker(store):
    with pytest.raises(QuotaError):
        with store.session('big',{}) as d:
            d.mkdir();(d/'heavy.bin').write_bytes(b'x'*(3*1024**2));store.check('big')
    assert store.meta('big')['state']=='failed'

def test_insufficient_reservation_or_free_space_blocks_admission(store,monkeypatch):
    atomic(store.root/'reservations.json',{'other':store.config['max_bytes']})
    with pytest.raises(QuotaError):
        with store.session('new',{}):pass
    assert not store.run_root('new').exists()

def test_symlink_hardlink_fifo_are_refused(store,tmp_path):
    ext=tmp_path/'secret';ext.write_text('do-not-read')
    for mode in ('symlink','hardlink','fifo'):
        p=store.root/'unsafe'
        if mode=='symlink':p.symlink_to(ext)
        elif mode=='hardlink':os.link(ext,p)
        else:os.mkfifo(p)
        with pytest.raises(StorageError):store.check()
        p.unlink()
    assert ext.read_text()=='do-not-read'

def test_grace_period_and_age_gates(store):
    completed(store);store.seal('example',reclaimable=['reject.safetensors'])
    assert not store.prune_plan('example')['files']
    p=store.prune_plan('example',minimum_age_seconds=0);q=store.quarantine(p,p['plan_sha256'])
    store.config['grace_seconds']=1000
    with pytest.raises(StorageError):store.purge_plan(q['quarantine_id'])

def test_timeline_hash_tampering_detected(store):
    completed(store);p=store.run_root('example')/'timeline.json';v=read(p);v[0]['event']='tampered';atomic(p,v)
    with pytest.raises(StorageError):store.event('example','another-event')

def test_stale_reservation_recovery_requires_free_lease(store):
    rr=store.run_root('stale');rr.mkdir();atomic(rr/'record.json',{'state':'running'})
    atomic(store.root/'reservations.json',{'stale':100})
    with store.locked(rr/'.lease'):
        with pytest.raises(StorageError):store.recover('stale')
    store.recover('stale');assert read(store.root/'reservations.json')=={}
    assert store.meta('stale')['state']=='failed'

def test_cross_store_prune_packet_not_accepted(store,tmp_path):
    completed(store);store.seal('example',reclaimable=['reject.safetensors']);p=store.prune_plan('example',minimum_age_seconds=0)
    p['store_id']='00000000-0000-0000-0000-000000000000'
    with pytest.raises(StorageError):store.quarantine(p,p['plan_sha256'])

def test_manifest_retained_after_rejected_output_pruning(store):
    completed(store);manifest=store.seal('example',reclaimable=['reject.safetensors'])
    p=store.prune_plan('example',minimum_age_seconds=0);store.quarantine(p,p['plan_sha256'])
    assert read(store.run_root('example')/'manifest.json')==manifest
    with pytest.raises(StorageError):
        with store.session('example',{'purpose':'test'},resume=True):pass

@pytest.mark.parametrize('bad',[-1,True,0,'100'])
def test_bad_reservations_cannot_manufacture_capacity(store,bad):
    atomic(store.root/'reservations.json',{'other':bad})
    with pytest.raises(StorageError):
        with store.session('new',{}):pass
    assert not store.run_root('new').exists()

def test_sealed_evidence_cannot_be_reopened_for_execution(store):
    completed(store);store.seal('example')
    with pytest.raises(StorageError):
        with store.session('example',{'purpose':'test'},resume=True):pass

def test_purge_receipt_cannot_redirect_to_metadata(store):
    completed(store);store.seal('example',reclaimable=['reject.safetensors'])
    p=store.prune_plan('example',minimum_age_seconds=0);q=store.quarantine(p,p['plan_sha256'])
    path=store.root/'quarantine'/q['quarantine_id']/'receipt.json';r=read(path)
    r['moved'][0]['slot']='receipt.json';atomic(path,r)
    with pytest.raises(StorageError):store.purge_plan(q['quarantine_id'])
    assert path.is_file()
