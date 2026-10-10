import json
from pathlib import Path
import pytest
from PIL import Image
from tools.prune_legacy_contact_sheets import plan,run
from tools.reproducible_build import digest


@pytest.fixture
def cache(tmp_path):
    assets=tmp_path/'course/assets';base=assets/'render'
    old=base/'old';current=base/'current';old.mkdir(parents=True);current.mkdir()
    doc=assets.parent/'Study_Guide.docx';doc.write_bytes(b'retained Word')
    pdf=current/'Study_Guide.pdf';pdf.write_bytes(b'retained PDF')
    (base/'render_report.json').write_text(json.dumps({'pdf_name':'current/Study_Guide.pdf',
        'docx_sha256':digest(doc),'pdf_sha256':digest(pdf),'structure_pass':True,'geometry_issue_pages':0}))
    sheet=old/'overview-0001-0012.png';Image.new('RGB',(1500,2240),'white').save(sheet)
    (old/'render-report.json').write_text(json.dumps({'contact_sheets':[sheet.name],'visual_review':{'status':'pending'}}))
    return assets,sheet


def test_plan_is_read_only_and_application_needs_explicit_approval(cache):
    assets,sheet=cache;report=plan(assets)
    assert len(report['files'])==1 and sheet.exists()
    with pytest.raises(ValueError):run(assets,apply=True)
    assert sheet.exists()
    assert run(assets,apply=True,authorize_legacy=True)['files']==1
    assert not sheet.exists() and (assets.parent/'Study_Guide.docx').exists()


def test_unlisted_or_changed_images_are_preserved(cache):
    assets,sheet=cache
    extra=sheet.with_name('personal.png');Image.new('RGB',(1500,2240),'blue').save(extra)
    report=sheet.parent/'render-report.json'
    data=json.loads(report.read_text());data['contact_sheet_sha256']={sheet.name:'0'*64};report.write_text(json.dumps(data))
    result=run(assets,apply=True,authorize_legacy=True)
    assert result['files']==0 and extra.exists() and sheet.exists()


def test_unsafe_recorded_path_and_current_mismatch_fail(cache):
    assets,sheet=cache;record=sheet.parent/'render-report.json'
    record.write_text(json.dumps({'contact_sheets':['../../private.png']}))
    with pytest.raises(ValueError):plan(assets)
    record.write_text(json.dumps({'contact_sheets':[sheet.name]}))
    (assets.parent/'Study_Guide.docx').write_bytes(b'changed')
    with pytest.raises(ValueError):plan(assets)
    assert sheet.exists()


def test_manual_reviewed_sheets_are_not_deleted(cache):
    assets,sheet=cache
    (sheet.parent/'render-report.json').write_text(json.dumps({'contact_sheets':[sheet.name],
        'visual_review':{'status':'approved','reviewed_pages':[1]}}))
    assert run(assets,apply=True,authorize_legacy=True)['files']==0 and sheet.exists()
