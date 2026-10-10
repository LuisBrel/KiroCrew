#!/usr/bin/env python3
"""Unsigned, nonempty simulator verification with source and toolchain evidence."""
from __future__ import annotations
import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from generate_apple_project import generate, ROOT


def capture(arguments: list[str]) -> str:
    return subprocess.run(arguments,check=True,capture_output=True,text=True,timeout=30).stdout


def valid_summary(summary: dict) -> bool:
    count=summary.get('totalTestCount',0)
    return isinstance(count,int) and count>0 and summary.get('passedTests')==count and summary.get('failedTests')==0 and summary.get('skippedTests')==0


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument('--xcodegen')
    parser.add_argument('--destination',help='Explicit xcodebuild simulator destination; never a physical device')
    parser.add_argument('--report-dir',type=Path)
    args=parser.parse_args()
    if not shutil.which('xcodebuild') or not shutil.which('xcrun'):
        print(json.dumps({'status':'NOT_RUN_ENVIRONMENT_UNAVAILABLE','reason':'Xcode is required'}));return 2
    output=(args.report_dir or Path(tempfile.mkdtemp(prefix='apple-protocol-dormant-native-'))).resolve()
    output.mkdir(parents=True,exist_ok=True)
    bundle=output/'Atlas.xcresult'
    if bundle.exists(): raise RuntimeError('Refusing to overwrite a previous result bundle; choose a new report directory')
    project=generate(args.xcodegen)
    destination=args.destination
    if destination is None:
        devices=json.loads(capture(['xcrun','simctl','list','devices','available','--json']))['devices']
        candidates=[item for runtime,items in sorted(devices.items(),reverse=True) if '.iOS-' in runtime for item in items if item.get('isAvailable') and 'iPhone' in item['name']]
        if not candidates: print(json.dumps({'status':'NOT_RUN_ENVIRONMENT_UNAVAILABLE','reason':'No iOS simulator available'}));return 2
        destination=f"platform=iOS Simulator,id={candidates[0]['udid']}"
    if not destination.startswith('platform=iOS Simulator,'):
        raise ValueError('Only explicit iOS Simulator destinations are permitted by this verification command')
    arguments=['xcodebuild','-project',str(project),'-scheme','Atlas','-testPlan','.generated-Atlas','-destination',destination,'-derivedDataPath',str(output/'DerivedData'),'-resultBundlePath',str(bundle),'CODE_SIGNING_ALLOWED=NO','-parallel-testing-enabled','NO','test']
    with (output/'xcodebuild.log').open('w') as log:
        process=subprocess.run(arguments,cwd=ROOT,check=False,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
    summary={}
    if bundle.is_dir():
        summary=json.loads(capture(['xcrun','xcresulttool','get','test-results','summary','--path',str(bundle),'--format','json']))
    passed=process.returncode==0 and valid_summary(summary)
    report={'status':'PASS' if passed else 'FAIL','scope':'unsigned-iOS-simulator-unit-and-UI-tests','generated_at':datetime.now(UTC).isoformat(),'command':arguments,'exit_code':process.returncode,'xcode':capture(['xcodebuild','-version']).strip(),'destination':destination,'summary':summary,'log_sha256':hashlib.sha256((output/'xcodebuild.log').read_bytes()).hexdigest(),'not_covered':['physical devices','production signing','notarization','TestFlight','App Store submission','independent agent competence']}
    (output/'native-report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':report['status'],'tests':summary.get('totalTestCount',0),'passed':summary.get('passedTests',0),'report':str(output/'native-report.json')}))
    return 0 if passed else 1

if __name__=='__main__': raise SystemExit(main())
