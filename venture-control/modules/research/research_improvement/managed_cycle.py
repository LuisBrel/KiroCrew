#!/usr/bin/env python3
"""Owner-invoked managed experiments. No daemon, new app, or implicit publication."""
from __future__ import annotations
import argparse
import hashlib
import json
import platform
from importlib import metadata
from pathlib import Path
import model_cycle
from storage import Store, StorageError, read, digest
from telemetry import Observer

HERE=Path(__file__).resolve().parent

def scope(policy=None):
    packages={}
    for package in ('torch','safetensors','psutil'):
        try:packages[package]=metadata.version(package)
        except metadata.PackageNotFoundError:packages[package]=None
    environment={'python':platform.python_version(),'system':platform.system(),
                 'release':platform.release(),'machine':platform.machine(),'packages':packages}
    return {'domain':'model-research','purpose':'fixed synthetic model-cycle reference',
            'source_sha256':{p:hashlib.sha256((HERE/p).read_bytes()).hexdigest() for p in
             ('model_cycle.py','storage.py','telemetry.py','managed_cycle.py','reporting.py','worker.lock.json','backends/tiny_context.py')},
            'native_task_id':None,'classification':'synthetic-no-private-data','observation_policy':policy or {},'environment':environment}

def execute(store,run_id,*,resume=False,max_jobs=3,gpu=False,max_rss_bytes=2*1024**3,min_ram_bytes=256*1024**2):
    # The installed source boundary also applies even if the store was configured
    # on another machine before a source tree moved.
    source_root=HERE.parents[3]
    if store.root.is_relative_to(source_root) or source_root.is_relative_to(store.root):raise StorageError('Source and data overlap')
    worker=HERE/model_cycle.WORKER_PATH
    lock=read(HERE/'worker.lock.json')
    if hashlib.sha256(worker.read_bytes()).hexdigest()!=lock['worker_sha256']:raise StorageError('Imported worker drift')
    observer=Observer(store,run_id,gpu=gpu,max_rss_bytes=max_rss_bytes,min_ram_bytes=min_ram_bytes)
    policy={'gpu':gpu,'max_rss_bytes':max_rss_bytes,'min_ram_bytes':min_ram_bytes,'interval':observer.interval,'storage_policy_sha256':digest(store.config)}
    with store.session(run_id,scope(policy),resume=resume) as data:
        try:
            result=model_cycle.run(HERE,data,lock['worker_sha256'],resume=resume,max_jobs=max_jobs,observer=observer)
        except model_cycle.PauseStudy:
            return {'status':'paused','run_id':run_id,'native_run':False}
        return {'status':'completed-local-study','run_id':run_id,'scientific_verdict':result['verdict']['status'],'promoted':False}

def seal_model_run(store,run_id):
    root=store.run_root(run_id)/'data';report=read(root/'report.json')
    selected=report['selection']['selected'];reclaimable=[];pins=[]
    for p in root.glob('*/model.safetensors'):
        rel=p.relative_to(root).as_posix()
        if p.parent.name.startswith('base-') or (selected and p.parent.name.startswith(selected+'-')):pins.append(rel)
        else:reclaimable.append(rel)
    return store.seal(run_id,reclaimable=reclaimable,pins=pins)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('init','run','status','seal','report','prune-plan','quarantine','purge-plan','purge','restore-plan','restore','recover'))
    p.add_argument('--storage-root',type=Path,required=True)
    p.add_argument('--source-root',type=Path,action='append')
    p.add_argument('--run-id');p.add_argument('--resume',action='store_true');p.add_argument('--max-jobs',type=int,default=3)
    p.add_argument('--max-bytes',type=int,default=8*1024**3);p.add_argument('--max-run-bytes',type=int,default=2*1024**3)
    p.add_argument('--min-free-bytes',type=int,default=2*1024**3)
    p.add_argument('--max-rss-bytes',type=int,default=2*1024**3);p.add_argument('--min-ram-bytes',type=int,default=256*1024**2)
    p.add_argument('--gpu-metrics',action='store_true')
    p.add_argument('--plan',type=Path);p.add_argument('--confirm-digest');p.add_argument('--quarantine-id')
    a=p.parse_args(argv)
    if a.action=='init':
        if not a.source_root:p.error('init requires at least one actual --source-root')
        store=Store.initialize(a.storage_root,list(dict.fromkeys([HERE.parents[3],*a.source_root])),max_bytes=a.max_bytes,max_run_bytes=a.max_run_bytes,min_free_bytes=a.min_free_bytes)
        result={'status':'external-store-initialized','store_id':store.config['store_id']}
    else:
        store=Store(a.storage_root)
        if a.action in ('run','seal','report','prune-plan','recover') and not a.run_id:p.error('--run-id required')
        if a.action=='run':result=execute(store,a.run_id,resume=a.resume,max_jobs=a.max_jobs,gpu=a.gpu_metrics,max_rss_bytes=a.max_rss_bytes,min_ram_bytes=a.min_ram_bytes)
        elif a.action=='status':result=store.check(a.run_id)
        elif a.action=='seal':
            manifest=seal_model_run(store,a.run_id);result={'sealed':True,'files':len(manifest['files'])}
        elif a.action=='report':
            from reporting import export_report
            result=export_report(store,a.run_id)
        elif a.action=='prune-plan':result=store.prune_plan(a.run_id)
        elif a.action=='purge-plan':result=store.purge_plan(a.quarantine_id)
        elif a.action=='restore-plan':result=store.restore_plan(a.quarantine_id)
        elif a.action in ('quarantine','purge','restore'):
            if not a.plan or not a.confirm_digest:p.error('exact plan file and --confirm-digest required')
            result=getattr(store,a.action)(read(a.plan),a.confirm_digest)
        else:store.recover(a.run_id);result={'status':'reservation-recovered-not-rerun'}
    print(json.dumps(result,indent=2,allow_nan=False));return 0

if __name__=='__main__':raise SystemExit(main())
