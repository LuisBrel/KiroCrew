"""Fixed calculations and an optional, explicitly approved container runner."""
from __future__ import annotations
import asyncio
import hashlib
import json
import os
import platform
import shutil
import sys
import uuid
from pathlib import Path
from .common import StudioError, dumps, now, require
ROOT=Path(__file__).resolve().parent.parent
MAX_OUTPUT=1_000_000

async def bounded_process(argv: list[str],payload: bytes,seconds: float,*,env: dict | None=None) -> dict:
    p=await asyncio.create_subprocess_exec(*argv,stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE,env=env)
    async def read(stream):
        result=bytearray()
        while True:
            chunk=await stream.read(16384)
            if not chunk:break
            result.extend(chunk)
            require(len(result)<=MAX_OUTPUT,'output_limit','Execution exceeded its output limit.',413)
        return bytes(result)
    async def send():
        try:p.stdin.write(payload);await p.stdin.drain()
        except (BrokenPipeError,ConnectionResetError):pass
        finally:p.stdin.close()
    tasks=[asyncio.create_task(send()),asyncio.create_task(read(p.stdout)),asyncio.create_task(read(p.stderr)),asyncio.create_task(p.wait())]
    try:
        _,out,err,code=await asyncio.wait_for(asyncio.gather(*tasks),seconds)
        return {'stdout':out.decode('utf-8','replace'),'stderr':err.decode('utf-8','replace'),'returncode':code}
    except asyncio.TimeoutError:raise StudioError('execution_timeout','Execution exceeded its approved time limit.',408)
    finally:
        if p.returncode is None:
            try:p.kill()
            except ProcessLookupError:pass
            await p.wait()
        for t in tasks:
            if not t.done():t.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)

async def sampling(spec: dict) -> dict:
    path=ROOT/'tools/sampling_worker.py';codehash=hashlib.sha256(path.read_bytes()).hexdigest()
    started=now()
    result=await bounded_process([sys.executable,'-I',str(path)],dumps(spec).encode(),25,env={**({'SYSTEMROOT':os.environ['SYSTEMROOT']} if 'SYSTEMROOT' in os.environ else {}),'PATH':os.defpath,'PYTHONIOENCODING':'utf-8'})
    require(result['returncode']==0,'calculation_failed','The fixed sampling worker failed.',502)
    try:data=json.loads(result['stdout'])
    except ValueError:raise StudioError('calculation_failed','The sampling worker returned invalid output.',502)
    return {'status':'completed','tool':'sampling','synthetic':True,'input':spec,'output':data,'code_sha256':codehash,'code':path.read_text(encoding='utf-8'),'started_at':started,'finished_at':now(),'environment':{'python':sys.version,'platform':platform.platform()},'limitations':['Fixed educational simulation; no empirical human data.','Seeded PRNG algorithms can differ between interpreter versions.'],'execution':result}

DOCKER_BOOTSTRAP='import json,sys; d=json.load(sys.stdin); exec(compile(d["code"],"approved_experiment.py","exec"),{"__name__":"__main__"})'
def docker_argv(binary: str,image: str,name: str) -> list[str]:
    return [binary,'run','--pull=never','--name',name,'--rm','--no-healthcheck','--log-driver','none','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','512m','--memory-swap','512m','--cpus','1','--pids-limit','64','--user','65534:65534','--tmpfs','/tmp:rw,noexec,nosuid,size=64m','--workdir','/tmp','--env','PYTHONIOENCODING=utf-8','-i','--entrypoint','python',image,'-I','-c',DOCKER_BOOTSTRAP]

async def docker_run(spec: dict) -> dict:
    binary=shutil.which('docker');require(bool(binary),'docker_unavailable','Docker is not installed. No host-execution fallback is permitted.',503)
    check=await bounded_process([binary,'image','inspect',spec['image'],'--format','{{.Id}}'],b'',15)
    require(check['returncode']==0 and check['stdout'].strip()==spec['image'],'image_unavailable','The exact approved image is not available locally. Pull/install it separately after reviewing its source.',409)
    volumes=await bounded_process([binary,'image','inspect',spec['image'],'--format','{{json .Config.Volumes}}'],b'',15)
    require(volumes['returncode']==0 and volumes['stdout'].strip() in ('null','{}'),'image_volumes_refused','Image-declared volumes are not permitted. Select an image without VOLUME declarations.',409)
    name='research-studio-'+uuid.uuid4().hex
    start=now(); result=None;cleanup_error=False
    try:
        result=await bounded_process(docker_argv(binary,spec['image'],name),dumps({'code':spec['code']}).encode(),spec['seconds'])
    finally:
        # Killing the docker CLI does not prove the daemon's container stopped.
        async def cleanup():
            try:
                await bounded_process([binary,'rm','-f',name],b'',15)
                inspected=await bounded_process([binary,'container','ls','--all','--filter','name=^/'+name+'$','--format','{{.Names}}'],b'',10)
                require(inspected['returncode']==0 and not inspected['stdout'].strip(),'container_stop_unconfirmed','Container removal was not confirmed. Inspect Docker manually.',503)
            except (OSError,StudioError):
                raise StudioError('container_stop_unconfirmed','Could not confirm removal of container '+name+'. Inspect Docker before another run.',503)
        await asyncio.shield(cleanup())
    return {'status':'completed' if result['returncode']==0 else 'failed','tool':'docker','synthetic':False,'input':spec,'output':result,'code_sha256':hashlib.sha256(spec['code'].encode()).hexdigest(),'image_id':spec['image'],'started_at':start,'finished_at':now(),'isolation':'No mounts/network; read-only root; unprivileged UID; bounded resources. Container isolation is not a proof against kernel/runtime vulnerabilities.'}


async def iris(spec: dict) -> dict:
    path=ROOT/'tools/iris_worker.py';dataset=ROOT/'examples/iris-study/data/iris.csv'
    provenance=json.loads((dataset.parent/'provenance.json').read_text(encoding='utf-8'))
    require(hashlib.sha256(dataset.read_bytes()).hexdigest()==provenance['sha256'],'dataset_changed','The bundled dataset changed; review provenance before another run.',409)
    started=now()
    result=await bounded_process([sys.executable,'-I',str(path)],dumps(spec).encode(),30,env={**({'SYSTEMROOT':os.environ['SYSTEMROOT']} if 'SYSTEMROOT' in os.environ else {}),'PATH':os.defpath,'PYTHONIOENCODING':'utf-8'})
    require(result['returncode']==0,'calculation_failed','The fixed Iris study worker failed. No result was accepted.',502)
    try:data=json.loads(result['stdout'])
    except ValueError:raise StudioError('calculation_failed','The fixed worker returned invalid JSON.',502)
    require(data['dataset_sha256']==provenance['sha256'],'dataset_changed','The worker did not use the approved dataset.',409)
    return {'status':'completed','tool':'iris','synthetic':False,'educational':True,'input':spec,'output':data,'code_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'code':path.read_bytes().decode('utf-8'),'dataset_csv':dataset.read_text(encoding='utf-8'),'dataset_provenance':provenance,'started_at':started,'finished_at':now(),'environment':{'python':sys.version,'platform':platform.platform()},'limitations':data['limitations'],'execution':result}
