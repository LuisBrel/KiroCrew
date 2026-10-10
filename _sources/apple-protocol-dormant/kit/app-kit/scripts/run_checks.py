#!/usr/bin/env python3
"""Run allowlisted checks and save scoped evidence; preview unless --execute --trust-code."""
from __future__ import annotations
import argparse,json,os,platform,re,signal,subprocess,sys,uuid
from pathlib import Path
from kitlib import KIT_ROOT,now,sha,tree_digest,git_revision,write_json,no_symlink_ancestors,within


def plan(profile,repo,project=None,scheme=None,destination=None,package=None,configuration='Debug'):
    repo=repo.expanduser().resolve()
    if not repo.is_dir():raise ValueError('Repository is missing')
    if configuration not in {'Debug','Release'}:raise ValueError('Only explicit Debug/Release configurations supported')
    if profile=='kit':return [sys.executable,str(KIT_ROOT/'scripts/check_kit.py')],KIT_ROOT
    if profile=='tools':return [sys.executable,'-m','unittest','discover','-s',str(KIT_ROOT/'scripts'),'-p','test_*.py','-v'],KIT_ROOT
    if profile=='core':
        if package:
            p=Path(package);p=p if p.is_absolute() else repo/p
            no_symlink_ancestors(p);p=p.resolve()  # before resolve(), or a symlinked package is never seen
            if not p.is_relative_to(repo) or not (p/'Package.swift').is_file():raise ValueError('Select a Swift package within the target repository')
        else:
            if repo!=KIT_ROOT.resolve():raise ValueError('Attached/external repository requires --package; kit tests do not prove the host app')
            p=KIT_ROOT/'starter/FieldBriefCore'
        return ['swift','test','--package-path',str(p)],p
    if profile not in {'simulator-build','simulator-test'}:raise ValueError('Unknown check profile')
    if platform.system()!='Darwin':raise ValueError('Native profile needs a Mac; no simulated success')
    if not project or not scheme:raise ValueError('Native profile needs exact project/workspace and scheme')
    pr=Path(project);pr=pr if pr.is_absolute() else repo/pr
    no_symlink_ancestors(pr);pr=pr.resolve()
    if not pr.is_relative_to(repo) or not pr.exists() or pr.suffix not in {'.xcodeproj','.xcworkspace'}:raise ValueError('Select a real project/workspace within the target repository')
    if not scheme.strip() or scheme.startswith('-'):raise ValueError('Invalid scheme')
    if profile=='simulator-test' and not destination:raise ValueError('Tests need an explicit available simulator ID')
    if destination and not re.fullmatch(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',destination):raise ValueError('Use an actual simulator UUID')
    dest='generic/platform=iOS Simulator' if not destination else 'platform=iOS Simulator,id='+destination
    cmd=['xcodebuild','-workspace' if pr.suffix=='.xcworkspace' else '-project',str(pr),'-scheme',scheme,'-configuration',configuration,'-destination',dest,'-derivedDataPath',str(repo/'.local/DerivedData'/uuid.uuid4().hex)]
    if profile=='simulator-test':cmd+=['-resultBundlePath',str(repo/'.local/evidence'/(uuid.uuid4().hex+'.xcresult'))]
    # No skip-macro/plugin-validation, provisioning, signing or upload flags.
    cmd+=['build' if profile=='simulator-build' else 'test','CODE_SIGNING_ALLOWED=NO']
    return cmd,repo


def execute(command,cwd,log,timeout):
    start=now();timed_out=False
    with log.open('wb') as out:
        try:
            proc=subprocess.Popen(command,cwd=cwd,stdout=out,stderr=subprocess.STDOUT,start_new_session=True)
            try:code=proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out=True
                try:
                    if os.name=='posix':os.killpg(proc.pid,signal.SIGTERM)
                    else:proc.terminate()
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    if os.name=='posix':os.killpg(proc.pid,signal.SIGKILL)
                    else:proc.kill()
                    proc.wait()
                except ProcessLookupError:pass
                code=124
        except OSError as e:out.write(('Unable to start command: '+type(e).__name__).encode());code=127
    return {'started_at':start,'completed_at':now(),'exit_code':code,'timed_out':timed_out,'status':'passed' if code==0 else 'failed'}


def log_test_summary(profile,text):
    """Zero tests must not become a pass solely because a process returned zero."""
    if profile=='tools':
        counts=re.findall(r'Ran (\d+) tests? in ',text)
        ok=re.findall(r'^OK(?: \(([^)]*)\))?\s*$',text,re.M)
        passed=bool(counts) and int(counts[-1])>0 and bool(ok) and not ok[-1]
        result={'test_count':int(counts[-1]) if counts else 0,'tests_verified':passed}
        if counts and ok and ok[-1]:result['reason']='unittest reported '+ok[-1]+'; skipped or expected-failure tests are not accepted as evidence'
        return result
    if profile=='core':
        rows=[(int(c),int(f)) for c,f in re.findall(r'Executed (\d+) tests?, with (\d+) failures?',text)]
        # Last nonempty XCTest aggregate; a following Swift Testing "0 tests" isn't evidence of failure.
        count=max((c for c,_ in rows),default=0)
        return {'test_count':count,'tests_verified':count>0 and all(f==0 for _,f in rows)}
    raise ValueError('No log test adapter for '+profile)


def native_summary_valid(data):
    if not isinstance(data,dict):return False
    passed=data.get('passedTests');failed=data.get('failedTests');skipped=data.get('skippedTests')
    return (type(passed) is int and passed>0 and type(failed) is int and failed==0
            and type(skipped) is int and skipped==0 and data.get('result')=='Passed')


def native_evidence(command,repo):
    result=Path(command[command.index('-resultBundlePath')+1])
    no_symlink_ancestors(result)
    if not result.is_dir():raise ValueError('xcresult bundle is missing')
    details={}
    for subcommand in ('summary','tests'):
        proc=subprocess.run(['xcrun','xcresulttool','get','test-results',subcommand,'--path',str(result)],capture_output=True,text=True,timeout=60)
        if proc.returncode:raise ValueError('xcresulttool schema/command failed; inspect installed Xcode help')
        data=json.loads(proc.stdout)
        if subcommand=='summary' and not native_summary_valid(data):raise ValueError('Native summary has zero, skipped, failing or unreadable tests')
        target=result.parent/(result.stem+'-'+subcommand+'.json');write_json(target,data)
        details[subcommand]={'path':str(target.relative_to(repo)),'sha256':sha(target)}
        if subcommand=='summary':details['test_count']=data['passedTests']
        if subcommand=='tests' and command[command.index('-scheme')+1]=='FieldBrief':
            encoded=json.dumps(data)
            if not all(name in encoded for name in ('FieldBriefTests','FieldBriefUITests')):
                raise ValueError('FieldBrief result tree does not contain both unit and UI bundles')
    details['result_bundle']=str(result.relative_to(repo));details['tests_verified']=True
    return details


def run(profile,repo,project=None,scheme=None,destination=None,timeout=300,package=None,configuration='Debug'):
    repo=repo.expanduser().resolve();cmd,cwd=plan(profile,repo,project,scheme,destination,package,configuration)
    outdir=repo/'.local/evidence';no_symlink_ancestors(outdir);outdir.mkdir(parents=True,exist_ok=True)
    ident=uuid.uuid4().hex;log=outdir/(ident+'.log');receipt=outdir/(ident+'.json')
    before=tree_digest(repo);kit_before=tree_digest(KIT_ROOT)
    result=execute(cmd,cwd,log,timeout)
    verification={}
    if result['status']=='passed':
        try:
            if profile in {'core','tools'}:
                verification=log_test_summary(profile,log.read_text(encoding='utf-8',errors='replace'))
                if not verification['tests_verified']:raise ValueError(verification.get('reason') or 'No nonempty passing test suite in output')
            elif profile=='simulator-test':verification=native_evidence(cmd,repo)
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            result['status']='blocked_test_evidence';verification['error']=str(exc)
    after=tree_digest(repo);kit_after=tree_digest(KIT_ROOT)
    data={'schema_version':2,'receipt_id':ident,'profile':profile,'repo_root':str(repo),'kit_root':str(KIT_ROOT),'subject_root':str(cwd),'command':cmd,'cwd':str(cwd),'platform':platform.platform(),'revision':git_revision(repo),'tree_sha256_before':before,'tree_sha256_after':after,'tree_unchanged':before==after,'kit_tree_sha256_before':kit_before,'kit_tree_sha256_after':kit_after,'log_path':str(log.relative_to(repo)),'log_sha256':sha(log),**result,'verification':verification,
          'limitations':'Local evidence is not tamper-proof attestation. Inspect logs, counts and environment. Kit/tool profiles validate KIT_ROOT, never host-app behavior.'}
    if before!=after or kit_before!=kit_after:data['status']='blocked_source_tree_changed'
    write_json(receipt,data)
    return receipt,data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',choices=['kit','tools','core','simulator-build','simulator-test']);p.add_argument('--repo',type=Path,default=KIT_ROOT);p.add_argument('--project');p.add_argument('--scheme');p.add_argument('--simulator-id');p.add_argument('--package');p.add_argument('--configuration',choices=['Debug','Release'],default='Debug');p.add_argument('--timeout',type=int,default=300);p.add_argument('--execute',action='store_true');p.add_argument('--trust-code',action='store_true');a=p.parse_args()
    try:
        if not 1<=a.timeout<=1800:raise ValueError('Timeout must be 1..1800 seconds')
        cmd,cwd=plan(a.profile,a.repo,a.project,a.scheme,a.simulator_id,a.package,a.configuration)
        if not a.execute:print(json.dumps({'execute':False,'command':cmd,'cwd':str(cwd),'requires_code_review':True},indent=2))
        else:
            if not a.trust_code:raise ValueError('Review repository/build code, then pass --trust-code explicitly')
            path,data=run(a.profile,a.repo,a.project,a.scheme,a.simulator_id,a.timeout,a.package,a.configuration)
            print(json.dumps({'receipt':str(path),**data},indent=2));raise SystemExit(0 if data['status']=='passed' else 2)
    except (ValueError,OSError) as e:p.exit(2,str(e)+'\n')
