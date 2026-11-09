"""Regressions from the release review, with no live host or user files."""
import hashlib
import os
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
# storage.py needs POSIX fcntl locks (README: Windows is unsupported); skip, do not error.
pytest.importorskip("fcntl", reason="research_improvement storage requires POSIX fcntl locks")
import storage as S
import reporting as R
import managed_cycle as C

@pytest.fixture
def store(tmp_path):
    source=tmp_path/'source';source.mkdir()
    s=S.Store.initialize(tmp_path/'runtime',[source],max_bytes=16*1024**2,max_run_bytes=2*1024**2,min_free_bytes=0,grace_seconds=0)
    with s.session('example',{'purpose':'fixture'}) as d:
        d.mkdir();(d/'discard.bin').write_bytes(b'unwanted');(d/'retained.safetensors').write_bytes(b'baseline')
        S.atomic(d/'report.json',{'plan_sha256':'a'*64,'verdict':{'status':'unpromoted'},'development':[],'heldout':[]})
    s.seal('example',reclaimable=['discard.bin'],pins=['retained.safetensors'])
    return s

def snapshot(root):
    return {p.relative_to(root).as_posix():(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns) for p in root.rglob('*') if p.is_file()}

def test_report_export_is_idempotent_and_does_not_grow_storage(store):
    a=R.export_report(store,'example');before=snapshot(store.root)
    b=R.export_report(store,'example')
    assert a==b
    assert snapshot(store.root)==before

def test_source_boundary_includes_whole_app_checkout(tmp_path,monkeypatch):
    apps=tmp_path/'apps';here=apps/'venture-control/modules/research/research_improvement';here.mkdir(parents=True)
    other=tmp_path/'unrelated-source';other.mkdir()
    s=S.Store.initialize(apps/'heavy-data',[other],max_bytes=16*1024**2,max_run_bytes=2*1024**2,min_free_bytes=0)
    monkeypatch.setattr(C,'HERE',here)
    with pytest.raises(S.StorageError,match='Source'):
        C.execute(s,'should-not-launch')
    assert not s.run_root('should-not-launch').exists()

def quarantine(store):
    plan=store.prune_plan('example',minimum_age_seconds=0)
    return store.quarantine(plan,plan['plan_sha256'])['quarantine_id']

def test_quarantine_restore_preserves_bytes_pins_and_seal(store):
    data=store.run_root('example')/'data';before=(data/'discard.bin').read_bytes()
    qid=quarantine(store);plan=store.restore_plan(qid)
    with pytest.raises(S.StorageError):store.restore(plan,'0'*64)
    assert not (data/'discard.bin').exists()
    result=store.restore(plan,plan['plan_sha256'])
    assert result['run_sealed'] is True and result['native_approval_verified'] is False
    assert (data/'discard.bin').read_bytes()==before
    assert (data/'retained.safetensors').read_bytes()==b'baseline'
    assert store.meta('example')['sealed'] is True
    with pytest.raises(S.StorageError):store.purge_plan(qid)
    with pytest.raises(S.StorageError):store.restore_plan(qid)

def test_restore_never_overwrites_newer_work(store):
    qid=quarantine(store);plan=store.restore_plan(qid)
    p=store.run_root('example')/'data/discard.bin';p.write_text('newer user output')
    with pytest.raises(S.StorageError):store.restore(plan,plan['plan_sha256'])
    assert p.read_text()=='newer user output'
    assert (store.root/'quarantine'/qid/'0').exists()

def test_restored_files_need_a_new_distinct_retention_plan(store):
    original=store.prune_plan('example',minimum_age_seconds=0);qid=store.quarantine(original,original['plan_sha256'])['quarantine_id']
    restore=store.restore_plan(qid);store.restore(restore,restore['plan_sha256'])
    fresh=store.prune_plan('example',minimum_age_seconds=0)
    assert fresh['plan_sha256']!=original['plan_sha256']
    store.quarantine(fresh,fresh['plan_sha256'])
    assert (store.root/'quarantine'/qid/'receipt.json').exists()

def test_partial_purge_records_intention_and_never_claims_complete(store,monkeypatch):
    qid=quarantine(store);plan=store.purge_plan(qid)
    original=Path.unlink
    def blocked(path,*args,**kwargs):
        if path.parent.name==qid and path.name=='0':raise OSError('injected filesystem failure')
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'unlink',blocked)
    with pytest.raises(OSError):store.purge(plan,plan['plan_sha256'])
    q=store.root/'quarantine'/qid
    assert S.read(q/'purge-intent.json')['complete'] is False
    assert S.read(q/'receipt.json')['purged'] is False
    assert (q/'0').exists()
    with pytest.raises(S.StorageError):store.restore_plan(qid)

def test_partial_restore_never_claims_complete_and_does_not_destroy_quarantine(store,monkeypatch):
    qid=quarantine(store);plan=store.restore_plan(qid)
    def denied(*args,**kwargs):raise OSError('injected filesystem failure')
    monkeypatch.setattr(S.os,'link',denied)
    with pytest.raises(OSError):store.restore(plan,plan['plan_sha256'])
    q=store.root/'quarantine'/qid
    assert S.read(q/'restore-intent.json')['complete'] is False
    assert S.read(q/'receipt.json')['restored'] is False
    assert (q/'0').exists()
    with pytest.raises(S.StorageError):store.restore_plan(qid)

def test_export_checks_budget_before_creating_any_files(store):
    before=snapshot(store.root)
    # A deliberately tiny remaining budget, changed only inside this fixture.
    usage=store.check('example');store.config['max_run_bytes']=usage['run_logical_bytes']+1
    with pytest.raises(S.QuotaError):R.export_report(store,'example')
    assert not (store.run_root('example')/'exports').exists()
    assert snapshot(store.root)==before

@pytest.mark.parametrize('value',['=SUM(1,2)','+cmd','-cmd','@SUM(A1:A2)','\t=HYPERLINK("x")'])
def test_csv_text_is_not_an_executable_spreadsheet_formula(value):
    assert R.safe_csv(value).startswith("'")
    assert R.safe_csv(-0.5)==-0.5
    assert R.safe_csv('candidate-1')=='candidate-1'

def test_unchanged_export_remains_stable_after_unrelated_store_growth(store):
    first=R.export_report(store,'example')
    with store.session('unrelated',{'scope':'unrelated'}) as d:d.mkdir();(d/'output.txt').write_text('unrelated activity')
    assert R.export_report(store,'example')==first

def test_source_init_prevents_create_race_from_adopting_an_existing_directory(tmp_path,monkeypatch):
    src=tmp_path/'src';src.mkdir();root=tmp_path/'new';original=Path.mkdir
    def raced(path,*args,**kwargs):
        if path==root and not path.exists():
            original(path,mode=0o700)
            (path/'owner-file.txt').write_text('KEEP')
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,'mkdir',raced)
    with pytest.raises(FileExistsError):S.Store.initialize(root,[src])
    assert (root/'owner-file.txt').read_text()=='KEEP'
    assert not (root/'store.json').exists()

def test_observer_failure_closes_sampler_and_file(store,monkeypatch):
    import telemetry as T
    observer=T.Observer(store,'example')
    original=store.event
    def fail(*args,**kwargs):raise OSError('injected timeline write failure')
    monkeypatch.setattr(store,'event',fail)
    with pytest.raises(OSError):observer.start('failing-start',os.getpid())
    assert observer.file is None and observer.sampler is None

def test_no_gpu_is_explicitly_unavailable_not_a_zero_usage_measurement(monkeypatch):
    import types,telemetry as T
    provider=types.SimpleNamespace(nvmlInit=lambda:None,nvmlShutdown=lambda:None,nvmlDeviceGetCount=lambda:0)
    monkeypatch.setitem(sys.modules,'pynvml',provider)
    sampler=T.Sampler(os.getpid(),gpu=True)
    try:result=sampler.sample()
    finally:sampler.close()
    assert result['gpu']['status']=='unavailable'
    assert result['gpu']['devices']==[]
