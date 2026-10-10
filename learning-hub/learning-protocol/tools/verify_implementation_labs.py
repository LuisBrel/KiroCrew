"""Execute only maintained, explicitly allowlisted teaching programs, never arbitrary course code."""
from __future__ import annotations
import importlib.util
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))


def run():
    folder=ROOT/'knowledge/python-zero-to-ai/implementation-labs'
    records=[]
    for name in ('manual_mlp','numpy_decoder','task_store','bounded_jobs'):
        path=folder/(name+'.py')
        spec=importlib.util.spec_from_file_location('maintained_'+name,path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result=module.demo()
        if name=='manual_mlp':
            passed=result['gradient_max_abs_error']<5e-6 and result['training_loss']<result['initial_loss']*.2 and result['checkpoint_prediction_parity']
        elif name=='numpy_decoder':
            passed=result['gradient_max_abs_error']<5e-6 and result['training_loss']<result['initial_loss']*.5 and result['round_trip'] and result['causal_test']
        elif name=='bounded_jobs':passed=all(result[k] for k in ('ordered_results','bounded_active_jobs','timeout_visible','cancelled_children_joined'))
        else:passed=all(result[k] for k in ('idempotent_retry','cross_tenant_read_denied','conflicting_retry_rejected')) and result['rollback_preserved_count']==1
        records.append({'program':name,'code_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                        'passed':bool(passed),'observed':result})
    import subprocess
    for name in ('process_supervision','distributed_gradient','research_ablation'):
        path=folder/(name+'.py')
        completed=subprocess.run([sys.executable,str(path)],text=True,capture_output=True,timeout=45)
        if completed.returncode:raise RuntimeError('Maintained program failed: '+name+'\n'+completed.stderr[-2000:])
        result=json.loads(completed.stdout)
        passed=(result.get('no_owned_child_leak') if name=='process_supervision' else
                result.get('max_gradient_error',1)<1e-10 and result.get('stale_replica_rejected') if name=='distributed_gradient' else
                result.get('repeatability') and len(result.get('all_runs',[]))==8)
        records.append({'program':name,'code_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'passed':bool(passed),'observed':result})
    report={'passed':all(r['passed'] for r in records),'programs':records,
            'python':sys.version.split()[0],
            'optional_torch_lab':'Run separately in the pinned optional environment; not silently claimed by the compiler test suite.',
            'scope':'Fixed authored toy tasks. Not general language ability, research novelty or production security.'}
    out=ROOT/'output/_checks/implementation-labs.json';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    result=run();print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
