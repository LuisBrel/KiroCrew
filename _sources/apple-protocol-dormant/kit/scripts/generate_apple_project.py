#!/usr/bin/env python3
"""Generate Atlas and resolve the versioned test-plan template against real target IDs."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PRODUCT = ROOT/'apps/golden-reference-product'


def generate(executable: str | None = None) -> Path:
    generator=executable or os.environ.get('XCODEGEN') or shutil.which('xcodegen')
    if not generator: raise RuntimeError('XcodeGen 2.46.0 is required; set XCODEGEN to its executable path')
    version=subprocess.run([generator,'--version'],check=True,capture_output=True,text=True,timeout=15).stdout.strip()
    if '2.46.0' not in version: raise RuntimeError(f'Unverified generator version: {version}; expected 2.46.0')
    template=json.loads((PRODUCT/'Tests/Atlas.xctestplan').read_text())
    generated=PRODUCT/'.generated-Atlas.xctestplan'
    generated.write_text(json.dumps(template,indent=2)+'\n')
    subprocess.run([generator,'generate','--spec',str(PRODUCT/'project.yml')],cwd=PRODUCT,check=True,timeout=60)
    project=PRODUCT/'Atlas.xcodeproj'
    converted=subprocess.run(['plutil','-convert','json','-o','-',str(project/'project.pbxproj')],check=True,capture_output=True,text=True,timeout=15)
    objects=json.loads(converted.stdout)['objects']
    targets={value['name']:key for key,value in objects.items() if value.get('isa')=='PBXNativeTarget'}
    requested=[entry['target']['name'] for entry in template['testTargets']]
    if not requested or len(set(requested))!=len(requested) or not set(requested).issubset(targets):
        raise RuntimeError('Test-plan names must resolve to distinct generated targets')
    for entry in template['testTargets']:
        entry['target']['identifier']=targets[entry['target']['name']]
        entry['target']['containerPath']='container:Atlas.xcodeproj'
    expansion=template['defaultOptions']['targetForVariableExpansion']
    expansion['identifier']=targets[expansion['name']]
    expansion['containerPath']='container:Atlas.xcodeproj'
    generated.write_text(json.dumps(template,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':'GENERATED','project':str(project),'test_targets':requested,'generator':version}))
    return project


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument('--xcodegen');args=parser.parse_args()
    generate(args.xcodegen)
    return 0

if __name__=='__main__': raise SystemExit(main())
