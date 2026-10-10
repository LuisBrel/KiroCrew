import copy
import json
from pathlib import Path
import subprocess
import sys
import pytest
from docx import Document
from tools.claim_evidence import audit as evidence_audit, content_hash
from tools.build_docs import BuildContext
from tools.unified_study_guide import build_unified_guide
from tools.unified_quality import audit
from tools.validate_research_sources import validate as validate_research
from tests.test_claim_evidence import specimen, NOW

ROOT=Path(__file__).resolve().parents[1]


def run_cli(tmp_path,*args):
    return subprocess.run([sys.executable,str(ROOT/'tools/grounding_cli.py'),*map(str,args)],
        cwd=tmp_path,text=True,capture_output=True,timeout=30)


def test_initialization_requires_explicit_write_and_never_replaces_review(tmp_path):
    p=tmp_path/'course.json';p.write_text(json.dumps({'units':[{'summary':'Original text.'}]}));before=p.read_bytes()
    r=run_cli(tmp_path,'init',p);assert r.returncode==0 and p.read_bytes()==before
    r=run_cli(tmp_path,'init',p,'--apply');assert r.returncode==0
    initialized=p.read_bytes();assert not json.loads(initialized)['grounding']['claims']
    r=run_cli(tmp_path,'init',p,'--apply');assert r.returncode!=0 and p.read_bytes()==initialized


def test_cli_refuses_unapproved_expansion_or_report_overwrite(tmp_path):
    p=tmp_path/'course.json';p.write_text('{"units": []}');before=p.read_bytes()
    r=run_cli(tmp_path,'init',p,'--mode','verified_expansion','--apply')
    assert r.returncode!=0 and p.read_bytes()==before
    r=run_cli(tmp_path,'audit',p,'--output',p)
    assert r.returncode!=0 and p.read_bytes()==before


def test_strict_audit_fails_for_an_ordinary_unassessed_contract(tmp_path):
    p=tmp_path/'course.json';p.write_text('{"units": [{"summary": "Text"}]}')
    assert run_cli(tmp_path,'audit',p).returncode==0
    assert run_cli(tmp_path,'audit',p,'--require-reviewed').returncode!=0


def test_research_manifest_pass_is_explicitly_not_support_verification():
    data=json.loads((ROOT/'input/python_zero_to_ml_ai/research_sources.json').read_text())
    report=validate_research(data)
    assert report['valid'] and report['claim_support_verified'] is False
    assert 'Metadata only' in report['validation_scope']


def test_single_guide_renders_evidence_scope_and_keeps_support_internal(tmp_path):
    package=specimen(tmp_path)
    package.update(meta={'course_name':'Evidence fixture','course_code':'EF','course_type':'conceptual',
                        'language':'en','assessment_type':'practice','generated_from':['fixture.txt']},
                   how_to_use='Attempt a question.',glossary=[],assessment={})
    unit=package['units'][0];unit.update(number='1',title='Geometry',objectives=['Inspect a definition.'])
    unit['sections'][0].update(number='1.1',title='Squares')
    package['grounding']['content_sha256']=content_hash(package)
    package['grounding']['coverage_claim']='partial'
    out=tmp_path/'out';out.mkdir()
    before=copy.deepcopy(package)
    doc=build_unified_guide(package,BuildContext(package,[tmp_path,out]))
    assert package==before
    text='\n'.join(p.text for p in doc.paragraphs)
    assert 'Evidence and uncertainty' in text
    assert 'Source-support review recorded' in text
    assert 'not a guarantee' in text or 'not a conclusion proved' in text
    assert 'How to challenge or check it' in text
    assert (out/'assets/evidence/source.txt').is_file()
    assert (out/'assets/claim_evidence_report.json').is_file()
    docx=out/'Study_Guide.docx';doc.save(docx)
    contract=out/'assets/study_package.json';contract.write_text(json.dumps(package))
    report=audit(docx,contract)
    assert report['structural_status']=='pass',report['errors']
    assert report['grounding']['status']=='partial_review'
    assert report['publication_status']=='draft'
    assert len(list(out.glob('*.docx')))==1


def test_required_grounding_without_ledger_is_rejected():
    from tools.validate_study_package import validate
    from tools.enrich_unified_courses import universalize
    from tests.test_comprehensive_unified_standard import sample
    p=universalize(sample(),'sample');p['meta']['grounding_required']=True
    r=validate(p)
    assert not r['valid'] and any('requires an explicit' in e for e in r['errors'])


@pytest.mark.parametrize('authorization',['','Please research and compare external sources.'])
def test_pipeline_preserves_explicit_research_permission_in_handoff(authorization,tmp_path):
    import os
    import shutil
    import uuid
    slug='evidence-route-'+uuid.uuid4().hex[:12]
    # UNIVERSITY_ROOT moves the pipeline's input/ and output/ to tmp_path, not the real LP tree.
    env={**os.environ,'UNIVERSITY_ROOT':str(tmp_path)}
    course=tmp_path/'input'/slug;out=tmp_path/'output'/slug
    try:
        course.mkdir(parents=True)
        (course/'COURSE_PROJECT.md').write_text('# Course\nCourse Type: conceptual\n## Unit 1\n### 1.1 Source\n')
        (course/'source.md').write_text('A fictional one-section source fixture.')
        command=[sys.executable,str(ROOT/'scripts/run_course_pipeline.py'),slug,'--to-stage','validate']
        if authorization:command+=['--research-authorization',authorization]
        run=subprocess.run(command,cwd=ROOT,text=True,capture_output=True,timeout=60,env=env)
        assert run.returncode==3,run.stdout+run.stderr
        job=json.loads((out/'assets/authoring/synthesis-job.json').read_text())
        assert job['research_authorization']==authorization
        assert job['grounding_mode']==('verified_expansion' if authorization else 'source_only')
        assert not (course/'study_package.json').exists()
    finally:
        shutil.rmtree(course,ignore_errors=True);shutil.rmtree(out,ignore_errors=True)


def test_every_existing_course_discloses_incomplete_claim_review():
    from tools.claim_evidence import field_inventory
    count=0
    for path in (ROOT/'input').glob('*/study_package.json'):
        data=json.loads(path.read_text());report=evidence_audit(data,root=path.parent)
        assert report['valid'],(path.parent.name,report['errors'])
        assert data['grounding']['coverage_claim']=='partial'
        assert not report['publication_ready']
        assert report['coverage']['fields_total']==len(field_inventory(data))
        count+=1
    assert count>=11
