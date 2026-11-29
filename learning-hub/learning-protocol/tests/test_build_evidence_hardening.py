"""Build-command unit tests and real PDF receipt integrity checks.

Subprocess mocks test orchestration only, not the complete course build suite.
"""
from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import pymupdf as fitz
import pytest
from tests.host_caps import symlink_to
from scripts import check_build
from tools import rebuild_unified_guides as batch
from tools import gen_utils
from tools import render_pipeline, reproducible_build


def receipt(tmp_path,pages=2):
    assets=tmp_path/'assets';directory=assets/'render'/'revision';directory.mkdir(parents=True)
    path=directory/'Study_Guide.pdf'
    document=fitz.open()
    for index in range(pages):
        page=document.new_page();page.insert_text((72,72),'Synthetic receipt fixture '+str(index+1))
    document.save(path);document.close()
    identity={'dpi':110,'fixture':'unit-test identity; not a qualified production toolchain'}
    record={'docx_sha256':'a'*64,'pdf_sha256':reproducible_build.digest(path),
        'geometry_issue_pages':0,'structure_pass':True,'pages':pages,'page_count':pages,
        'page_geometry_issues':[],'pdf_name':'revision/Study_Guide.pdf','toolchain':identity,
        'toolchain_sha256':reproducible_build.key(identity)}
    return assets,record


def test_receipt_matches_real_pdf(tmp_path):
    assets,record=receipt(tmp_path)
    assert render_pipeline.evidence_errors(record,docx_hash='a'*64,assets=assets,verify_toolchain=False)==[]


@pytest.mark.parametrize('update',[
    {'pages':True},{'pages':0},{'pages':3,'page_count':3},{'page_count':False},{'page_count':7},
    {'geometry_issue_pages':False},{'geometry_issue_pages':True},{'geometry_issue_pages':None},
    {'page_geometry_issues':[{'page':1}]},{'page_geometry_issues':None},
    {'structure_pass':1},{'docx_sha256':'b'*64},{'pdf_sha256':'0'*64},
    {'pdf_name':None},{'pdf_name':[]},{'pdf_name':'../secret.pdf'},{'pdf_name':'/tmp/secret.pdf'},
    {'pdf_name':'C:\\secret.pdf'},{'pdf_name':'revision/secret.txt'},{'pdf_name':'a\x00.pdf'},
    {'toolchain':None},{'toolchain_sha256':'0'*64}])
def test_invalid_receipts_fail_as_errors(tmp_path,update):
    assets,record=receipt(tmp_path);record.update(update)
    assert render_pipeline.evidence_errors(record,docx_hash='a'*64,assets=assets,verify_toolchain=False)


@pytest.mark.parametrize('record',[None,[],1,True,'receipt'])
def test_nonobject_receipt_does_not_crash(record,tmp_path):
    assert render_pipeline.evidence_errors(record,docx_hash='a'*64,assets=tmp_path,verify_toolchain=False)


def test_hash_matching_but_invalid_pdf_is_not_accepted(tmp_path):
    assets,record=receipt(tmp_path);path=assets/'render'/record['pdf_name']
    path.write_bytes(b'not a PDF');record['pdf_sha256']=reproducible_build.digest(path)
    assert render_pipeline.evidence_errors(record,docx_hash='a'*64,assets=assets,verify_toolchain=False)


def test_pdf_symlink_escape_is_rejected(tmp_path):
    assets,record=receipt(tmp_path);path=assets/'render'/record['pdf_name']
    external=tmp_path/'outside.pdf';path.replace(external);symlink_to(path, external)
    assert render_pipeline.evidence_errors(record,docx_hash='a'*64,assets=assets,verify_toolchain=False)


@pytest.mark.parametrize('dpi',[True,False,71,241,110.0,'110',None,float('nan')])
def test_renderer_identity_requires_integer_bounded_dpi(dpi):
    with pytest.raises(ValueError,match='DPI'):
        reproducible_build.renderer_identity('/not/executed',dpi)


def setup_check(tmp_path,monkeypatch,args):
    root=tmp_path/'learning-protocol';root.mkdir()
    monkeypatch.setattr(check_build,'ROOT',root)
    monkeypatch.setattr(sys,'argv',['check_build.py',*args])
    monkeypatch.setitem(sys.modules,'tools.sync_portable_visuals',SimpleNamespace(prepare=lambda:{}))
    calls=[]
    def run(name,command,cwd,log,**kw):
        calls.append((name,command,cwd));log.write('Synthetic successful stage; this is an orchestration unit test.\n');return 0
    monkeypatch.setattr(check_build,'run_stage',run)
    return root,calls


@pytest.mark.parametrize('args,stage,render',[
    (['--all-courses'],'build',False),
    (['--all-courses','--office','/approved/soffice'],'build-render',True),
    (['--office','/approved/soffice'],'build-render',True)])
def test_build_flags_do_not_silently_skip_builds(tmp_path,monkeypatch,args,stage,render):
    root,calls=setup_check(tmp_path,monkeypatch,args)
    assert check_build.main()==0
    command=next(c for name,c,cwd in calls if name==stage)
    assert 'tools/rebuild_unified_guides.py' in command
    assert ('--render' in command)==render
    if '--all-courses' in args:assert 'introduction_to_computer_vision' not in command
    else:assert all(x in command for x in ('introduction_to_computer_vision','python_zero_to_ml_ai','german_a1_b2_researched'))
    report=json.loads((root/'output/_checks/check-report.json').read_text())
    assert report['render_requested']==render and report['learner_state_changed'] is False


def test_reproducibility_requested_remains_distinct(tmp_path,monkeypatch):
    root,calls=setup_check(tmp_path,monkeypatch,['--reproduce'])
    assert check_build.main()==0
    assert any(name=='repeatability' for name,_,_ in calls)
    assert not any(name in {'build','build-render'} for name,_,_ in calls)


@pytest.mark.parametrize('error,code',[(FileNotFoundError('fixture launch failed'),127),(subprocess.TimeoutExpired('fixture',2),124)])
def test_stage_launch_failures_are_in_final_report(tmp_path,monkeypatch,error,code):
    root,calls=setup_check(tmp_path,monkeypatch,[])
    def fail(name,command,cwd,log,**kw):
        if name=='environment':raise error
        calls.append(name);return 0
    monkeypatch.setattr(check_build,'run_stage',fail)
    assert check_build.main()==1
    report=json.loads((root/'output/_checks/check-report.json').read_text())
    assert report['stages'][0]['returncode']==code and not report['passed']
    assert 'studios' in calls


def test_sync_failure_is_not_a_false_pass(tmp_path,monkeypatch):
    root,_=setup_check(tmp_path,monkeypatch,[])
    def fail():raise OSError('missing canonical file')
    monkeypatch.setitem(sys.modules,'tools.sync_portable_visuals',SimpleNamespace(prepare=fail))
    assert check_build.main()==1
    report=json.loads((root/'output/_checks/check-report.json').read_text())
    assert report['sync_error'] and not report['passed']


def setup_batch(tmp_path,monkeypatch,args,courses=('alpha','beta')):
    root=tmp_path/'learning-protocol';root.mkdir()
    for name in courses:
        path=root/'input'/name/'study_package.json';path.parent.mkdir(parents=True);path.write_text('{}')
    monkeypatch.setattr(gen_utils, "INPUT_DIR", root / "input")
    monkeypatch.setattr(gen_utils, "OUTPUT_DIR", root / "output")
    monkeypatch.setattr(gen_utils, "PROGRAMS_DIR", root / "knowledge/learning-hub/programs")
    monkeypatch.setattr(batch,'ROOT',root);monkeypatch.setattr(sys,'argv',['rebuild_unified_guides.py',*args])
    calls=[]
    def run(command,**kw):calls.append(command);return SimpleNamespace(returncode=0)
    monkeypatch.setattr(batch.subprocess,'run',run)
    return root,calls


def test_no_contracts_is_not_a_successful_batch(tmp_path,monkeypatch):
    root,calls=setup_batch(tmp_path,monkeypatch,[],courses=())
    with pytest.raises(SystemExit) as error:batch.main()
    assert error.value.code==2 and not calls and not (root/'output').exists()


def test_unknown_course_preflight_preserves_output(tmp_path,monkeypatch):
    root,calls=setup_batch(tmp_path,monkeypatch,['alpha','missing'])
    with pytest.raises(SystemExit) as error:batch.main()
    assert error.value.code==2 and not calls and not (root/'output').exists()


def test_duplicate_courses_are_built_once(tmp_path,monkeypatch):
    root,calls=setup_batch(tmp_path,monkeypatch,['alpha','alpha','beta'])
    assert batch.main()==0
    assert [c[-1] for c in calls]==['alpha','beta']
    report=json.loads((root/'output/_batch/assets/rebuild_report.json').read_text())
    assert report['courses_attempted']==2 and report['courses_succeeded']==2 and report['published'] is False


def test_batch_launch_failure_is_recorded_and_other_courses_checked(tmp_path,monkeypatch):
    root,calls=setup_batch(tmp_path,monkeypatch,[])
    def run(command,**kw):
        calls.append(command)
        if command[-1]=='alpha':raise OSError('fixture failure')
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(batch.subprocess,'run',run)
    assert batch.main()==1 and len(calls)==2
    report=json.loads((root/'output/_batch/assets/rebuild_report.json').read_text())
    assert report['courses_succeeded']==1 and report['courses'][0]['stages'][0]['returncode']==127


@pytest.mark.parametrize('order,valid',[
    (['glossary','start','unit_0'],True),(['glossary','unit_A1'],True),
    (['glossary','unit_1','unit_2'],True),(['unit_0','glossary'],False),
    (['start','glossary','unit_1'],False),(['glossary'],False),([],False)])
def test_glossary_check_accepts_source_numbering_not_just_one(order,valid):
    from tools.unified_quality import _glossary_order_valid
    assert _glossary_order_valid(order) is valid


@pytest.mark.parametrize('data',[None,[],{'visuals':None},{'visuals':[None]},{'visuals':[],'count':True}])
def test_malformed_visual_manifest_is_a_reported_error(tmp_path,data):
    from tools.unified_quality import _visual_records
    path=tmp_path/'manifest.json';path.write_text(json.dumps(data))
    records,errors=_visual_records(path,tmp_path)
    assert errors
