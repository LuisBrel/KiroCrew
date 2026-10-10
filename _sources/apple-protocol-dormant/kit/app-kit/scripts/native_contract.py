#!/usr/bin/env python3
"""Static native-project contract; catches missing/disabled targets. Does NOT compile Swift."""
from __future__ import annotations
import json,re
from pathlib import Path
import yaml
from kitlib import KIT_ROOT,within


def validate(root: Path = KIT_ROOT) -> list[str]:
    errors=[]
    try:
        spec=yaml.safe_load((root/'starter/project.yml').read_text(encoding='utf-8'))
        targets=spec['targets']; scheme=spec['schemes']['FieldBrief']
        required={'FieldBrief':'application','FieldBriefTests':'bundle.unit-test','FieldBriefUITests':'bundle.ui-testing'}
        test_targets=scheme.get('test',{}).get('targets',[])
        tests={t if isinstance(t,str) else t.get('name'):t for t in test_targets}
        if len(test_targets)!=len(tests):errors.append('Duplicate native scheme test target')
        if scheme.get('test',{}).get('config')!='Debug':errors.append('Native Debug test action missing')
        if scheme.get('test',{}).get('gatherCoverageData') is not True:errors.append('Native coverage disabled')
        build=scheme.get('build',{}).get('targets',{})
        for name,kind in required.items():
            target=targets.get(name,{})
            if target.get('type')!=kind or target.get('platform')!='iOS':errors.append('Missing/wrong native target '+name)
            if name not in build or build.get(name)=='none' or (name!='FieldBrief' and build.get(name) not in ('all',['test'],['testing'])):errors.append('Native target absent/disabled in build action '+name)
            swift=[]
            for source in target.get('sources',[]):
                rel=source if isinstance(source,str) else source.get('path','')
                try:
                    path=within(root/'starter',rel)
                    swift.extend([path] if path.suffix=='.swift' else path.rglob('*.swift'))
                except (ValueError,OSError):errors.append('Missing/unsafe source for '+name+': '+str(rel))
            if not swift:errors.append('No Swift source for '+name)
            if kind.startswith('bundle.'):
                if name not in tests:errors.append('Missing native scheme test action entry '+name)
                entry=tests.get(name,{})
                if isinstance(entry,dict) and (entry.get('skipped') is True or entry.get('skippedTests') or entry.get('selectedTests')):errors.append('Native test target skips tests '+name)
                if not any(re.search(r'func\s+test[A-Z_a-z0-9]*\s*\(',p.read_text(encoding='utf-8')) for p in swift):errors.append('No XCTest methods for '+name)
                deps=target.get('dependencies',[])
                if not any(d.get('target')=='FieldBrief' for d in deps if isinstance(d,dict)):errors.append('Test host dependency missing '+name)
        unit_paths=[x if isinstance(x,str) else x.get('path') for x in targets.get('FieldBriefTests',{}).get('sources',[])]
        if 'FieldBriefCore/Tests/FieldBriefCoreTests' not in unit_paths:errors.append('Portable suite omitted from native unit target')
        if spec.get('options',{}).get('minimumXcodeGenVersion')!='2.46.0':errors.append('XcodeGen spec minimum differs from reviewed pin')
        core=root/'starter/FieldBriefCore/Tests/FieldBriefCoreTests/CoreTests.swift'
        if not core.is_file():errors.append('Portable core test suite missing')
        # Additional design tests must not mask deletion of the original product tests.
        expected_methods={
            'starter/Tests/FieldBriefUITests/SmokeTests.swift': [
                'testLaunchShowsPrototypeWarning','testCreateAndOpenJob',
                'testBlankTitleShowsError','testCancelledDraftDoesNotLeakIntoNextForm'],
            'starter/Tests/FieldBriefTests/DemoStoreTests.swift': [
                'testDemoIsExplicitAndContainsOnlySyntheticContent','testValidTitleIsTrimmed',
                'testInvalidInputDoesNotMutateJobs','testFreshStoreDoesNotClaimPersistence']}
        for rel,methods in expected_methods.items():
            path=root/rel
            if not path.is_file():errors.append('Required product test file missing: '+rel);continue
            declared=set(re.findall(r'func\s+(test[A-Za-z0-9_]+)\s*\(',path.read_text(encoding='utf-8')))
            if not set(methods)<=declared:errors.append('Required product tests removed: '+rel)
        ui=(root/'starter/AppleApp/ContentView.swift').read_text(encoding='utf-8')
        for identifier in ('prototype.warning','job.new','job.title','job.add','job.cancel','job.error'):
            if f'.accessibilityIdentifier("{identifier}")' not in ui:errors.append('Missing UI test accessibility identifier '+identifier)
        ci=root/'.github/workflows/native-ios.yml'
        if not ci.is_file():errors.append('Native macOS workflow missing')
        else:
            # BaseLoader prevents YAML 1.1 from interpreting the GitHub key "on" as True.
            workflow=yaml.load(ci.read_text(encoding='utf-8'),Loader=yaml.BaseLoader)
            on=workflow.get('on',{});triggers={on} if isinstance(on,str) else set(on)
            if triggers!={'workflow_dispatch'}:errors.append('Native CI must remain manual/opt-in')
            job=workflow.get('jobs',{}).get('native-ios',{})
            if job.get('runs-on')!='macos-15':errors.append('Native CI runner selection drifted')
            if workflow.get('permissions')!={'contents':'read'}:errors.append('CI permissions must be read-only')
            steps=job.get('steps',[])
            for step in steps:
                if 'uses' in step and not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}',step['uses']):errors.append('CI action not pinned to commit')
            body=ci.read_text(encoding='utf-8')
            for token in ('mac_validate.py','--execute','--trust-code','--configuration Release'):
                if token not in body:errors.append('Native CI lacks '+token)
            if 'pull_request_target' in workflow.get('on',{}):errors.append('Privileged PR trigger prohibited')
    except (OSError,ValueError,KeyError,TypeError,AttributeError,yaml.YAMLError) as exc:
        errors.append('Invalid native contract: '+str(exc))
    return errors

if __name__=='__main__':
    problems=validate()
    print(json.dumps({'static_native_contract':'failed' if problems else 'passed','errors':problems,'native_execution':'not_performed_by_this_check'},indent=2))
    raise SystemExit(bool(problems))
