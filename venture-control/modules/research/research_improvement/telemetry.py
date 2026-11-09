"""Bounded observer for owned child processes. Never reads command lines or secrets.

CPU/RSS/I/O are sampled; missed short children and missed peaks remain limitations.
NVIDIA is optional and device-wide counters are NOT attributed to this experiment.
Apple/MLX allocator metrics require an in-worker probe; unavailable is not zero.
"""
from __future__ import annotations
import hashlib
import json
import math
import os
from pathlib import Path
import time

class TelemetryLimit(RuntimeError): pass

def memory_headroom():
    import psutil
    available=psutil.virtual_memory().available
    cgroup=None
    try:
        limit=Path('/sys/fs/cgroup/memory.max').read_text().strip()
        used=int(Path('/sys/fs/cgroup/memory.current').read_text())
        if limit!='max':
            cgroup=max(0,int(limit)-used);available=min(available,cgroup)
    except (OSError,ValueError):pass
    return available,cgroup

class Sampler:
    def __init__(self,pid,*,gpu=False):
        import psutil
        self.psutil=psutil;self.parent=psutil.Process(pid);self.processes={}
        self.cpu_max={};self.io_max={};self.peak_rss=0;self.samples=0;self.missing=0
        self.started=time.monotonic();self.previous=None;self.nvml=None
        self.gpu_status='not-requested';self.gpu_reason='No accelerator observation was requested'
        if gpu:
            try:
                import pynvml
                pynvml.nvmlInit();self.nvml=pynvml;self.gpu_status='available';self.gpu_reason=None
            except Exception as exc:
                self.gpu_status='unavailable';self.gpu_reason=type(exc).__name__

    def sample(self):
        ps=self.psutil;now=time.monotonic();rss=0;threads=0;live=set()
        try: owned=[self.parent,*self.parent.children(recursive=True)]
        except (ps.NoSuchProcess,ps.AccessDenied):owned=[];self.missing+=1
        for p in owned:
            try:
                key=(p.pid,p.create_time());self.processes[key]=p;live.add(p.pid)
                with p.oneshot():
                    c=p.cpu_times();m=p.memory_info();rss+=m.rss;threads+=p.num_threads()
                    self.cpu_max[key]=max(self.cpu_max.get(key,0),c.user+c.system)
                    try:
                        io=p.io_counters();self.io_max[key]=(max(self.io_max.get(key,(0,0))[0],io.read_bytes),max(self.io_max.get(key,(0,0))[1],io.write_bytes))
                    except (ps.AccessDenied,AttributeError,NotImplementedError):pass
            except (ps.NoSuchProcess,ps.AccessDenied,ps.ZombieProcess):self.missing+=1
        total=sum(self.cpu_max.values());percent=None
        if self.previous:
            dt=now-self.previous[0]
            if dt>0:percent=max(0,100*(total-self.previous[1])/dt)
        self.previous=(now,total);self.samples+=1;self.peak_rss=max(self.peak_rss,rss)
        headroom,cgroup=memory_headroom();v=ps.virtual_memory()
        gpu=[]
        if self.nvml:
            nv=self.nvml
            try:
                device_count=nv.nvmlDeviceGetCount()
                if device_count==0:
                    self.gpu_status='unavailable';self.gpu_reason='No NVIDIA device detected'
                for i in range(min(device_count,16)):
                    h=nv.nvmlDeviceGetHandleByIndex(i)
                    row={'device_index':i,'scope':'device-wide-not-exclusive','gpu_utilization_percent':None,
                         'device_vram_used_bytes':None,'owned_process_vram_bytes':None,'board_power_watts':None}
                    try:row['gpu_utilization_percent']=nv.nvmlDeviceGetUtilizationRates(h).gpu
                    except Exception:pass
                    try:row['device_vram_used_bytes']=nv.nvmlDeviceGetMemoryInfo(h).used
                    except Exception:pass
                    try:
                        owned_bytes=[]
                        for p in nv.nvmlDeviceGetComputeRunningProcesses(h):
                            if p.pid in live and isinstance(p.usedGpuMemory,int) and 0<=p.usedGpuMemory<2**60:owned_bytes.append(p.usedGpuMemory)
                        row['owned_process_vram_bytes']=sum(owned_bytes) if owned_bytes else None
                    except Exception:pass
                    try:row['board_power_watts']=nv.nvmlDeviceGetPowerUsage(h)/1000
                    except Exception:pass
                    gpu.append(row)
            except Exception as exc:self.gpu_status='partial';self.gpu_reason=type(exc).__name__
        return {'utc_seconds':time.time(),'elapsed_seconds':now-self.started,'owned_cpu_seconds_lower_bound':total,
                'owned_cpu_percent_one_core_100':percent,'owned_rss_bytes_sum':rss,'owned_threads':threads,
                'owned_processes_observed':len(owned),'host_available_ram_bytes':v.available,
                'effective_ram_headroom_bytes':headroom,'cgroup_memory_headroom_bytes':cgroup,
                'host_swap_used_bytes':ps.swap_memory().used,
                'process_read_bytes_lower_bound':sum(x[0] for x in self.io_max.values()) if self.io_max else None,
                'process_write_bytes_lower_bound':sum(x[1] for x in self.io_max.values()) if self.io_max else None,
                'gpu':{'status':self.gpu_status,'reason':self.gpu_reason,'devices':gpu},
                'mlx_allocator_bytes':{'status':'unavailable','reason':'Requires a probe inside the actual MLX worker'},
                'sampling_errors':self.missing}

    def close(self):
        if self.nvml:
            try:self.nvml.nvmlShutdown()
            except Exception:pass
        return {'samples':self.samples,'sampled_peak_owned_rss_bytes_sum':self.peak_rss,
                'owned_cpu_seconds_lower_bound':sum(self.cpu_max.values()),'sampling_errors':self.missing,
                'gpu_status':self.gpu_status,'limitations':['Sampled peaks may miss short spikes.',
                 'RSS sums can double-count shared pages.','Short-lived children can escape sampling.',
                 'Device-wide GPU counters include unrelated work; energy is not inferred.',
                 'No command lines, usernames, environments, raw prompts or network addresses collected.']}

class Observer:
    def __init__(self,store,run_id,*,interval=0.25,max_samples=10000,max_rss_bytes=None,min_ram_bytes=0,gpu=False):
        if not 0.1<=interval<=10 or type(max_samples) is not int or not 1<=max_samples<=100000:
            raise ValueError('Invalid telemetry interval/bound')
        if (max_rss_bytes is not None and (type(max_rss_bytes) is not int or max_rss_bytes<1)) or type(min_ram_bytes) is not int or min_ram_bytes<0 or type(gpu) is not bool:
            raise ValueError('Invalid resource policy')
        self.store=store;self.run_id=run_id;self.interval=interval;self.max_samples=max_samples
        self.max_rss_bytes=max_rss_bytes;self.min_ram_bytes=min_ram_bytes;self.gpu=gpu
        self.file=None;self.sampler=None
    def start(self,job_id,pid):
        from storage import name
        name(job_id);self.store.check(self.run_id)
        path=self.store.run_root(self.run_id)/'telemetry'/(job_id+'.jsonl')
        self.sampler=Sampler(pid,gpu=self.gpu);self.count=0
        try:
            self.file=path.open('xb')
            self.store.event(self.run_id,'job-started',{'job_id':job_id,'sample_interval_seconds':self.interval})
        except BaseException:
            if self.file:self.file.close();self.file=None
            self.sampler.close();self.sampler=None
            raise
    def tick(self):
        row=self.sampler.sample();row['storage']=self.store.check(self.run_id)
        if self.count>=self.max_samples:raise TelemetryLimit('Telemetry sample budget exceeded')
        raw=(json.dumps(row,sort_keys=True,allow_nan=False)+'\n').encode()
        if self.file.tell()+len(raw)>16*1024*1024:raise TelemetryLimit('Telemetry byte budget exceeded')
        self.file.write(raw);self.file.flush();self.count+=1
        if self.max_rss_bytes is not None and row['owned_rss_bytes_sum']>self.max_rss_bytes:raise TelemetryLimit('Sampled process-tree RSS limit exceeded')
        if row['effective_ram_headroom_bytes']<self.min_ram_bytes:raise TelemetryLimit('RAM headroom floor exceeded')
    def finish(self,job_id,status):
        from storage import atomic
        if self.file:
            self.file.flush();os.fsync(self.file.fileno());self.file.close()
        summary=self.sampler.close() if self.sampler else {'status':'unavailable'}
        summary.update(status=status,sample_interval_seconds=self.interval)
        atomic(self.store.run_root(self.run_id)/'telemetry'/(job_id+'.summary.json'),summary)
        self.store.event(self.run_id,'job-'+status,{'job_id':job_id,'telemetry_samples':self.count})
        self.file=None;self.sampler=None
