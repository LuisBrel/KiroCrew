import json
from pathlib import Path
import zipfile
import pytest
from tools import release_bundle as rb
from tools.reproducible_build import digest


def fake_export(destination,slugs=None):
    assert not destination.exists(), 'Exporter must receive an absent directory'
    destination.mkdir(parents=True)
    (destination/'Study.docx').write_bytes(b'fictional unit-test document')
    (destination/'READ_ME.md').write_text('Test release')
    with zipfile.ZipFile(destination.with_suffix('.zip'),'w') as z:z.write(destination/'Study.docx','Study.docx')
    return {'manifest':{'source_commit':'fixture','files':[{'course':'test','filename':'Study.docx',
        'docx_sha256':'a'*64,'pdf_sha256':'b'*64,'pages':3}]}}


@pytest.fixture
def setup(tmp_path,monkeypatch):
    monkeypatch.setattr(rb,'ROOT',tmp_path)
    monkeypatch.setattr(rb,'export',fake_export)
    monkeypatch.setattr(rb,'checked_revision',lambda:'fixture')
    return tmp_path/'output/exports/release'


def test_staged_export_does_not_precreate_its_destination(setup):
    result=rb.bundle(setup)
    assert Path(result['directory']).is_dir()
    with zipfile.ZipFile(result['zip']) as z:
        assert 'RELEASE_MANIFEST.json' in z.namelist() and 'CHECKSUMS.sha256' in z.namelist()
        assert set(z.namelist())=={p.name for p in setup.iterdir()}


def test_existing_deliverable_is_never_overwritten(setup):
    setup.mkdir(parents=True);(setup/'personal.docx').write_bytes(b'personal')
    with pytest.raises(FileExistsError):rb.bundle(setup)
    assert (setup/'personal.docx').read_bytes()==b'personal'


def test_bad_interactive_input_leaves_no_partial_final_directory(setup):
    with pytest.raises(ValueError):rb.bundle(setup,interactive=[{'course':'not-in-bundle','html':'x','browser_receipt':'y'}])
    assert not setup.exists() and not setup.with_suffix('.zip').exists()
    assert not list(setup.parent.glob('.bundle-stage-*'))


def interactive_fixture(tmp_path,monkeypatch):
    html=tmp_path/'Guide.html';receipt=tmp_path/'browser.json'
    data={'source_docx_sha256':'a'*64,'pdf_sha256':'b'*64}
    html.write_text('<script id="learning-progress-data" type="application/json">'+json.dumps(data)+'</script>')
    report={key:True for key in ('passed','actual_download_reopened','checked_state_persisted',
        'live_unit_and_overall_percent','all_pages_and_text_preserved','json_export_import',
        'wrong_course_rejected','no_external_requests')}
    report.update(source_sha256=digest(html),sections=1,rendered_pages=3,runtime_errors=[])
    receipt.write_text(json.dumps(report))
    monkeypatch.setattr(rb,'inspect_html',lambda p:{'state':{'checked':{'one':False},'needs_review':[],'archived':[]},
        'manifest':{'items':[{'id':'one'}]},'snapshot_stale':False})
    return html,receipt,{'course':'test','docx_sha256':'a'*64,'pdf_sha256':'b'*64,'pages':3}


def test_interactive_must_match_exact_word_pdf_and_browser_receipt(tmp_path,monkeypatch):
    html,receipt,doc=interactive_fixture(tmp_path,monkeypatch)
    assert rb.interactive_record(html,receipt,doc)['actual_download_reopened']
    doc['docx_sha256']='c'*64
    with pytest.raises(ValueError):rb.interactive_record(html,receipt,doc)


def test_stale_browser_receipt_is_rejected(tmp_path,monkeypatch):
    html,receipt,doc=interactive_fixture(tmp_path,monkeypatch)
    html.write_text(html.read_text()+'changed')
    with pytest.raises(ValueError):rb.interactive_record(html,receipt,doc)


def test_final_zip_contains_interactive_not_just_old_word_bundle(setup,tmp_path,monkeypatch):
    html,receipt,doc=interactive_fixture(tmp_path,monkeypatch)
    result=rb.bundle(setup,interactive=[{'course':'test','html':str(html),'browser_receipt':str(receipt)}])
    with zipfile.ZipFile(result['zip']) as z:
        assert 'Guide.html' in z.namelist()
        manifest=json.loads(z.read('RELEASE_MANIFEST.json'))
        assert manifest['interactive_alternatives'][0]['sha256']==digest(html)
        for line in z.read('CHECKSUMS.sha256').decode().splitlines():
            checksum,name=line.split('  ',1)
            import hashlib
            assert hashlib.sha256(z.read(name)).hexdigest()==checksum


def test_default_retention_runs_only_after_complete_bundle_exists(setup,monkeypatch):
    called=[]
    def compact(root,records):
        assert setup.is_dir() and setup.with_suffix('.zip').is_file()
        called.append(records)
        return {'policy':'test','files':3,'bytes':20,'warnings_present':False}
    monkeypatch.setattr(rb,'compact_release_caches',compact)
    result=rb.bundle(setup)
    assert called and result['retention']['files']==3
    assert result['manifest']['cache_policy']=='compact-verified-render-caches-after-packaging'


def test_explicit_visual_review_retains_cache(setup,monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('Explicit retention ignored')
    monkeypatch.setattr(rb,'compact_release_caches',forbidden)
    result=rb.bundle(setup,keep_render_cache=True)
    assert result['retention']['policy']=='manual-retention'
    assert result['manifest']['cache_policy']=='manual-retention'
