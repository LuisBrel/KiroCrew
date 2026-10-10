"""Execute only the maintained, reviewed Python studio corpus—not arbitrary contracts.

This bounded runner is verification, not a security sandbox for hostile code.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]


def verify():
    corpora=[ROOT/'knowledge/python-zero-to-ai'/name for name in ('annotated-studios.json','visual-studios.json')]
    data={'studios':[s for corpus in corpora for s in json.loads(corpus.read_text())['studios']]};results=[]
    for studio in data['studios']:
        with tempfile.TemporaryDirectory(prefix='lp-studio-') as temp:
            path=Path(temp)/'example.py';path.write_text(studio['code'],encoding='utf-8')
            env={k:v for k,v in os.environ.items() if k in {'PATH','LANG','LC_ALL','SYSTEMROOT','WINDIR'}}
            env.update(HOME=temp,TMPDIR=temp,PYTHONIOENCODING='utf-8',PYTHONUTF8='1')
            result=subprocess.run([sys.executable,'-I',str(path)],cwd=temp,env=env,capture_output=True,text=True,timeout=15)
        results.append({'id':studio['id'],'passed':result.returncode==0 and result.stdout==studio['expected_stdout'],
                        'returncode':result.returncode,'stdout':result.stdout,'expected_stdout':studio['expected_stdout'],
                        'stderr':result.stderr,'code_sha256':hashlib.sha256(studio['code'].encode()).hexdigest()})
    return {'passed':all(r['passed'] for r in results),'python':sys.version.split()[0],
            'corpus_sha256':{corpus.name:hashlib.sha256(corpus.read_bytes()).hexdigest() for corpus in corpora},'checks':results,
            'scope':'Twelve maintained supplemental programs only. No full-model training, deployment validation, or learner mastery is implied.'}


if __name__=='__main__':
    report=verify(); target=ROOT/'output/python_zero_to_ml_ai/assets/annotated_studio_verification.json'
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
