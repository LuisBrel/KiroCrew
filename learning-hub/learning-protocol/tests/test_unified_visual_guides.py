"""Regression tests for the unified learner output; fixtures are not release evidence."""
from __future__ import annotations
import io
import json
import stat
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import pytest
from PIL import Image
from tools import archive_sources as archives
from tools.build_docs import BuildContext, build_study_guide
from tools.visual_assets import render_visual, visual_issues
from tools.unified_study_guide import _record
from tools.unified_quality import audit, digest
from tools.release_checks import inspect_docx
from tests.test_toolkit import package
import importlib.util as _importlib_util
import pytest as _pytest
NEEDS_MATPLOTLIB = _pytest.mark.skipif(_importlib_util.find_spec('matplotlib') is None,
                                       reason='draws with matplotlib (learning-hub/requirements.txt)')


def make_zip(entries):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,payload in entries:z.writestr(name,payload)
    return stream.getvalue()


def spec(kind='flow'):
    return {'id':'example-'+kind,'kind':kind,'title':'A teaching example','purpose':'Compare the stated relationship.','caption':'Synthetic illustration; no measured performance claim.','alt_text':'Two labelled stages connected in order.','nodes':['Input','Output']}


def built(tmp_path):
    source=tmp_path/'input';out=tmp_path/'output';source.mkdir();out.mkdir()
    data=package('procedural')
    path=source/'study_package.json';path.write_text(json.dumps(data))
    doc=build_study_guide(data,BuildContext(data,[source,out]))
    target=out/'Study_Guide.docx';doc.save(target)
    (out/'assets/study_package.json').write_text(json.dumps(data))
    return target,path,data


def test_nested_archive_retains_source_identity_and_excludes_generated():
    inner=make_zip([('Unit1.pdf',b'PDF fixture'),('study_pack/Study_Guide.docx',b'old output')])
    outer=make_zip([('Course/slides.zip',inner),('Course/lesson.txt',b'original'),('Course/study_outputs/notes.md',b'generated')])
    excluded=[];items=list(archives.archive_members(outer,exclusions=excluded))
    assert {x[0] for x in items}=={'Course/slides.zip!/Unit1.pdf','Course/lesson.txt'}
    assert len(excluded)==2


@pytest.mark.parametrize('name',['../escape.txt','/absolute.txt','C:\\escape.txt','safe/../../escape.txt'])
def test_archive_rejects_unsafe_paths(name):
    with pytest.raises(ValueError):list(archives.archive_members(make_zip([(name,b'text')])))


def test_archive_rejects_casefold_collisions():
    with pytest.raises(ValueError,match='Duplicate'):
        list(archives.archive_members(make_zip([('A.txt',b'a'),('a.txt',b'b')])))


def test_archive_rejects_symbolic_links():
    link=zipfile.ZipInfo('linked.txt');link.create_system=3;link.external_attr=(stat.S_IFLNK|0o777)<<16
    with pytest.raises(ValueError,match='symlink'):
        list(archives.archive_members(make_zip([(link,b'outside')])) )


def test_nested_archives_share_one_resource_budget(monkeypatch):
    monkeypatch.setattr(archives,'MAX_MEMBERS',2)
    inner=make_zip([('one.txt',b'1'),('two.txt',b'2')])
    with pytest.raises(ValueError,match='budget'):
        list(archives.archive_members(make_zip([('inner.zip',inner)])))


def test_import_preserves_a_differing_existing_source(tmp_path):
    z=tmp_path/'course.zip';z.write_bytes(make_zip([('Book/lesson.txt',b'new')]))
    destination=tmp_path/'course';target=destination/'sources/Book/lesson.txt'
    target.parent.mkdir(parents=True);target.write_bytes(b'existing')
    with pytest.raises(FileExistsError):archives.import_course_archive(z,destination)
    assert target.read_bytes()==b'existing'


def test_plot_requires_axis_labels_and_finite_data():
    value=spec('plot');value['series']=[{'x':[0,1],'y':[1,float('nan')]}]
    issues=visual_issues(value)
    assert any('axes' in x for x in issues)
    assert any('finite' in x for x in issues)


@NEEDS_MATPLOTLIB
@pytest.mark.parametrize('kind',['flow','mind_map','neural_network','segmentation','unet','detection','tracking'])
def test_diagram_has_embeddable_and_editable_assets(tmp_path,kind):
    result=render_visual(spec(kind),tmp_path)
    with Image.open(result['path']) as image:
        assert image.width>=800 and image.height>=300
    assert (tmp_path/result['svg']).is_file()
    root=ET.parse(tmp_path/result['svg']).getroot()
    assert root.tag.endswith('svg')
    assert json.loads((tmp_path/result['specification']).read_text())['alt_text']


@NEEDS_MATPLOTLIB
def test_unified_output_contains_solutions_and_resolving_internal_links(tmp_path):
    docx,contract,_=built(tmp_path)
    report=inspect_docx(docx)
    assert report['pass'],report
    with zipfile.ZipFile(docx) as z:xml=z.read('word/document.xml').decode()
    assert 'Worked_Examples.docx' not in xml
    assert 'Why this step' in xml
    assert 'Answers and correction guidance' in xml
    assert report['internal_links']>0


@NEEDS_MATPLOTLIB
def test_audit_does_not_approve_an_unrendered_guide(tmp_path):
    docx,contract,_=built(tmp_path)
    result=audit(docx,contract)
    assert result['structural_status']=='pass',result
    assert result['render_status']=='not_checked'
    assert result['visual_review_status']=='pending'
    assert result['publication_status']=='draft'


@NEEDS_MATPLOTLIB
def test_current_contract_cannot_silently_replace_build_contract(tmp_path):
    docx,contract,data=built(tmp_path)
    data['meta']['course_name']='Changed after build';contract.write_text(json.dumps(data))
    result=audit(docx,contract)
    assert result['structural_status']=='fail'
    assert any('differs from the contract' in x for x in result['errors'])


@NEEDS_MATPLOTLIB
def test_page_review_receipt_must_match_artifact_hashes_and_all_pages(tmp_path):
    docx,contract,_=built(tmp_path);assets=docx.parent/'assets';render=assets/'render';render.mkdir()
    # Test-only dummy bytes: this fixture tests metadata trust boundaries, not rendering.
    pdf=render/'fixture.pdf';pdf.write_bytes(b'test-only PDF placeholder')
    (render/'render_report.json').write_text(json.dumps({'docx_sha256':digest(docx),'pdf_name':pdf.name,'pdf_sha256':digest(pdf),'pages':2}))
    receipt={'docx_sha256':digest(docx),'pdf_sha256':digest(pdf),'reviewer':'test fixture','reviewed_pages':[1],'approved':True,'unresolved_issues':[]}
    (assets/'visual_review.json').write_text(json.dumps(receipt))
    result=audit(docx,contract)
    assert result['visual_review_status']=='incomplete_or_stale'
    assert result['publication_status']=='draft'
    receipt['reviewed_pages']=[1,2];receipt['docx_sha256']='wrong'
    (assets/'visual_review.json').write_text(json.dumps(receipt))
    assert audit(docx,contract)['publication_status']=='draft'


def test_questions_require_answers_and_unique_identifiers():
    bank=[]
    _record(bank,'Question','Answer',identifier='Q1')
    with pytest.raises(ValueError,match='Duplicate'):_record(bank,'Another','Answer',identifier='Q1')
    with pytest.raises(ValueError,match='required'):_record(bank,'Question','',identifier='Q2')


def test_render_profile_does_not_change_system_configuration(tmp_path):
    from tools.render_profile import initialize_profile
    profile=tmp_path/'isolated-profile';initialize_profile(profile)
    data=(profile/'user/registrymodifications.xcu').read_text()
    assert 'Carlito' in data and 'Aptos' in data
    assert 'OnScreenOnly' in data
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob('*') if p.is_file())==['isolated-profile/user/registrymodifications.xcu']
