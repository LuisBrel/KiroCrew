#!/usr/bin/env python3
"""Run checks and record actual outcomes; write reports OUTSIDE the app directory."""
from __future__ import annotations
import argparse
import ast
import datetime
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def source_fingerprint() -> dict:
    paths = []
    for directory in ('backend','ui','tools','tests','agents','skills','curriculum','method-packs','policies','workflows','requirements','examples'):
        paths += [p for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc',)]
    paths += [ROOT/'app.json',ROOT/'pytest.ini',ROOT/'.coveragerc',ROOT/'research/repository-review.json']
    items = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
    return {'sha256':hashlib.sha256(json.dumps(items,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'files':items}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--coverage',action='store_true')
    args = parser.parse_args()
    out = args.output.expanduser().resolve()
    if out == ROOT or out.is_relative_to(ROOT): parser.error('Choose a report directory outside the app; release source stays unchanged.')
    out.mkdir(parents=True,exist_ok=True)
    before=source_fingerprint()
    python_files = [p for d in ('backend','tools','tests','workflows') for p in (ROOT/d).rglob('*.py') if '__pycache__' not in p.parts]
    syntax_errors=[]
    for p in python_files:
        try:ast.parse(p.read_text(encoding='utf-8'),filename=str(p.relative_to(ROOT)))
        except SyntaxError as e:syntax_errors.append({'path':str(p.relative_to(ROOT)),'error':str(e)})
    node=shutil.which('node');js=[]
    if node:
        for p in sorted((ROOT/'ui').glob('*.mjs')):
            result=subprocess.run([node,'--check',str(p)],capture_output=True,text=True)
            js.append({'path':p.relative_to(ROOT).as_posix(),'exit_code':result.returncode,'stderr':result.stderr})
    env={k:v for k,v in os.environ.items() if k not in ('RS_GATEWAY_URL','RS_GATEWAY_TOKEN','RS_LOCAL_TOKEN')}
    env['COVERAGE_FILE']=str(out/'.coverage')
    # -p no:cacheprovider: this tool refuses an --output inside the app so the
    # release source stays unchanged, yet pytest's own cache directory is created
    # under cwd (ROOT) by default -- an unintended write in the one directory the
    # refusal above promises not to touch.
    command=[sys.executable,'-m','pytest','-q','--tb=short','-p','no:cacheprovider','--junitxml='+str(out/'junit.xml')]
    if args.coverage: command += ['--cov=backend','--cov-report=json:'+str(out/'coverage.json'),'--cov-report=term-missing']
    test=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True)
    (out/'pytest.txt').write_text(test.stdout+'\n'+test.stderr)
    counts={'tests':0,'passed':0,'failed':0,'errors':0,'skipped':0,'browser_tests':0}
    if (out/'junit.xml').is_file():
        tree=ET.parse(out/'junit.xml')
        for case in tree.iter('testcase'):
            counts['tests']+=1
            if 'test_browser' in case.get('classname',''):counts['browser_tests']+=1
            if case.find('failure') is not None:counts['failed']+=1
            elif case.find('error') is not None:counts['errors']+=1
            elif case.find('skipped') is not None:counts['skipped']+=1
            else:counts['passed']+=1
    after=source_fingerprint()
    distributions={}
    for name in ['aiohttp','pytest','pytest-asyncio','pytest-cov','playwright','cryptography','pypdf']:
        try:distributions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:distributions[name]=None
    report={'release':'Research Studio '+json.loads((ROOT/'app.json').read_text())['version'],'completed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'ok':test.returncode==0 and not syntax_errors and all(x['exit_code']==0 for x in js) and before==after,'test_exit_code':test.returncode,'counts':counts,'python_syntax':{'checked':len(python_files),'errors':syntax_errors},'esm_syntax':js if node else 'not run: Node unavailable','source_fingerprint':before,'source_unchanged_during_tests':before==after,'environment':{'python':sys.version,'platform':platform.platform(),'distributions':distributions,'node':subprocess.run([node,'--version'],capture_output=True,text=True).stdout.strip() if node else None,'chromium':shutil.which('chromium'),'kirocrew_cli':shutil.which('kirocrew'),'docker_cli':shutil.which('docker'),'quarto_cli':shutil.which('quarto')},'boundaries':['Browser tests mount the real ESM UI and bridge to real HTTP; managed-browser production navigation and token storage are not verified.','Model, native-route and Docker contracts use explicit test fixtures where live runtimes are unavailable.','This source suite does not verify the installed KiroCrew app, live model feedback, model-weight training, Docker experiment, Quarto render, dependency-freshness scan or penetration test.','Public and test-fixture challenge cases do not establish live model improvement or generalization; operator-authored independent cases require actual expert/data-independence review.', 'The sampling and Iris experiments actually execute, but this does not validate general scientific correctness or educational effectiveness.', 'Local PDF extraction uses pypdf; it does not establish figure interpretation, OCR, or secure isolation from malicious PDFs.']}
    if args.coverage and (out/'coverage.json').exists():
        report['coverage_totals']=json.loads((out/'coverage.json').read_text())['totals']
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('release','ok','counts','source_unchanged_during_tests')},indent=2))
    raise SystemExit(0 if report['ok'] else 1)


if __name__=='__main__':main()
