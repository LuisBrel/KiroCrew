"""Process-local measurements and termination behavior; no GPU hardware implied."""
import os,sys,time,json,subprocess
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
# storage.py needs POSIX fcntl locks (README: Windows is unsupported); skip, do not error.
pytest.importorskip("fcntl", reason="research_improvement storage requires POSIX fcntl locks")
from telemetry import Sampler,Observer,TelemetryLimit
from storage import Store
import model_cycle as M

def test_real_cpu_sampler_no_secrets_and_coverage():
    s=Sampler(os.getpid());first=s.sample()
    assert first['owned_cpu_percent_one_core_100'] is None
    sum(i*i for i in range(150000));second=s.sample();report=s.close()
    assert second['owned_cpu_seconds_lower_bound']>=first['owned_cpu_seconds_lower_bound']
    assert second['owned_rss_bytes_sum']>0 and second['effective_ram_headroom_bytes']>0
    assert second['gpu']['status']=='not-requested'
    assert second['mlx_allocator_bytes']['status']=='unavailable'
    assert not {'cmdline','environ','username','hostname'} & second.keys()
    assert report['samples']==2

def test_missing_gpu_provider_is_not_zero(monkeypatch):
    monkeypatch.setitem(sys.modules,'pynvml',None)
    s=Sampler(os.getpid(),gpu=True);r=s.sample();s.close()
    assert r['gpu']['status']=='unavailable' and r['gpu']['devices']==[]

def test_sampler_does_not_treat_device_gpu_as_experiment_specific(monkeypatch):
    import types
    fake=types.SimpleNamespace(nvmlInit=lambda:None,nvmlShutdown=lambda:None,nvmlDeviceGetCount=lambda:1,
         nvmlDeviceGetHandleByIndex=lambda n:n,nvmlDeviceGetUtilizationRates=lambda h:types.SimpleNamespace(gpu=34),
         nvmlDeviceGetMemoryInfo=lambda h:types.SimpleNamespace(used=100),nvmlDeviceGetComputeRunningProcesses=lambda h:[],nvmlDeviceGetPowerUsage=lambda h:5000)
    monkeypatch.setitem(sys.modules,'pynvml',fake)
    s=Sampler(os.getpid(),gpu=True);r=s.sample();s.close();d=r['gpu']['devices'][0]
    assert d['scope']=='device-wide-not-exclusive' and d['owned_process_vram_bytes'] is None
    assert d['board_power_watts']==5

def make_store(tmp_path):
    src=tmp_path/'src';src.mkdir()
    return Store.initialize(tmp_path/'runtime',[src],max_bytes=20*1024**2,max_run_bytes=2*1024**2,min_free_bytes=0)

def test_monitor_failure_kills_worker_and_records_failure(tmp_path):
    s=make_store(tmp_path);script=tmp_path/'worker.py';script.write_text('import time\ntime.sleep(30)\n')
    with s.session('run',{}) as data:
        data.mkdir();o=Observer(s,'run',max_rss_bytes=1)
        start=time.monotonic()
        with pytest.raises(TelemetryLimit):
            M.invoke(script,M.digest(script.read_bytes()),data,'job',{'path':'none','sha256':'a'*64},operation='train',seed=7,observer=o)
        assert time.monotonic()-start<10
        summary=json.loads((s.run_root('run')/'telemetry/job.summary.json').read_text())
        assert summary['status']=='failed'

def test_sample_limit_is_explicit(tmp_path):
    s=make_store(tmp_path)
    with s.session('run',{}) as d:
        d.mkdir();o=Observer(s,'run',max_samples=1);o.start('job',os.getpid());o.tick()
        with pytest.raises(TelemetryLimit):o.tick()
        o.finish('job','failed')
