#!/usr/bin/env python3
"""Opt-in native validation on macOS; never signs, uploads, publishes, installs, or erases simulators."""
from __future__ import annotations
import argparse,json,os,platform,re,subprocess,sys
from pathlib import Path
from kitlib import KIT_ROOT,load,no_symlink_ancestors
from run_checks import run


def select_simulator(data: dict, name: str | None = None, runtime: str | None = None) -> str:
    candidates=[]
    for runtime_id,devices in data.get('devices',{}).items():
        if not runtime_id.startswith('com.apple.CoreSimulator.SimRuntime.iOS-'):continue
        if runtime and runtime_id!=runtime:continue
        for device in devices:
            if device.get('isAvailable') is not True:continue
            if name and device.get('name')!=name:continue
            if not name and not device.get('name','').startswith('iPhone'):continue
            uid=device.get('udid','')
            if re.fullmatch(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',uid):candidates.append(uid)
    if len(candidates)!=1:raise ValueError('Specify an exact available simulator name AND runtime, or --simulator-id. No implicit latest-device selection.')
    return candidates[0]


def capture(command):
    proc=subprocess.run(command,capture_output=True,text=True,timeout=45)
    if proc.returncode:raise ValueError('Command failed: '+command[0]+' (inspect installed toolchain; no auto-fix)')
    return proc.stdout.strip()


def preflight() -> dict:
    if platform.system()!='Darwin':raise ValueError('Native validation requires macOS. This host cannot produce Apple-native evidence.')
    lock=load(KIT_ROOT/'config/toolchain-lock.json')
    xcode=capture(['xcodebuild','-version'])
    match=re.search(r'^Xcode\s+(\d+)',xcode,re.M)
    if not match or int(match[1])<lock['apple_submission']['minimum_xcode_major']:raise ValueError('Selected Xcode is below the reviewed minimum')
    sdk=capture(['xcrun','--sdk','iphoneos','--show-sdk-version'])
    if not re.match(r'^\d+\.',sdk) or int(sdk.split('.')[0])<lock['apple_submission']['minimum_ios_sdk_major']:raise ValueError('Selected iOS SDK is below the reviewed upload minimum')
    return {'xcode':xcode,'ios_sdk':sdk,'developer_dir':os.environ.get('DEVELOPER_DIR') or capture(['xcode-select','-p'])}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['doctor','generate','build','test'])
    p.add_argument('--repo',type=Path,default=KIT_ROOT)
    p.add_argument('--project',default='starter/FieldBrief.xcodeproj')
    p.add_argument('--scheme',default='FieldBrief')
    p.add_argument('--simulator-id');p.add_argument('--simulator-name');p.add_argument('--runtime')
    p.add_argument('--configuration',choices=['Debug','Release'],default='Debug')
    p.add_argument('--execute',action='store_true');p.add_argument('--trust-code',action='store_true')
    p.add_argument('--timeout',type=int,default=1200)
    a=p.parse_args(argv)
    if not a.execute:
        print(json.dumps({'mode':'preview','action':a.action,'repo':str(a.repo.expanduser().resolve()),'project':a.project,'scheme':a.scheme,'configuration':a.configuration,'native_available':platform.system()=='Darwin','note':'No native command executed. Execute/trust flags are required; no packages installed.'},indent=2));return 0
    if not a.trust_code:raise ValueError('Review the repository, packages/macros/plugins and build scripts; then pass --trust-code')
    if not 1<=a.timeout<=1800:raise ValueError('Timeout must be 1..1800')
    info=preflight();print(json.dumps(info,indent=2),flush=True)
    repo=a.repo.expanduser().resolve()
    if a.action=='doctor':return 0
    if a.action=='generate':
        # Generation is only for this starter. Never regenerate a host app project implicitly.
        if repo!=KIT_ROOT:raise ValueError('Starter generation only supports KIT_ROOT; use host-specific workflow for an existing app')
        spec=KIT_ROOT/'starter/project.yml';no_symlink_ancestors(spec)
        from native_contract import validate
        errors=validate()
        if errors:raise ValueError('Native contract failed: '+'; '.join(errors))
        version=capture(['xcodegen','--version']);expected=load(KIT_ROOT/'config/toolchain-lock.json')['xcodegen']['version']
        if not re.search(r'(?<![0-9])'+re.escape(expected)+r'(?![0-9.])',version):raise ValueError('XcodeGen version differs from reviewed lock: '+expected)
        command=['xcodegen','generate','--spec',str(spec),'--project',str(KIT_ROOT/'starter')]
        subprocess.run(command,cwd=KIT_ROOT/'starter',check=True,timeout=a.timeout)
        return 0
    simulator=a.simulator_id
    if a.action=='test':
        devices=json.loads(capture(['xcrun','simctl','list','devices','available','--json']))
        if simulator:
            allowed={d.get('udid') for runtime,ds in devices.get('devices',{}).items() if runtime.startswith('com.apple.CoreSimulator.SimRuntime.iOS-') for d in ds if d.get('isAvailable')}
            if simulator not in allowed:raise ValueError('Simulator ID is not an available iOS simulator')
        else:simulator=select_simulator(devices,a.simulator_name,a.runtime)
    path,receipt=run('simulator-test' if a.action=='test' else 'simulator-build',repo,a.project,a.scheme,simulator,a.timeout,configuration=a.configuration)
    print(json.dumps({'receipt':str(path),**receipt},indent=2))
    return 0 if receipt['status']=='passed' else 2

if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError,subprocess.SubprocessError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
