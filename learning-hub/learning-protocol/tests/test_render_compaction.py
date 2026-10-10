import hashlib,json
from pathlib import Path
from tools.compact_render_evidence import compact_course


def fixture(tmp_path):
    assets=tmp_path/'assets';render=assets/'render'
    for name in ('old','current'):
        folder=render/name;folder.mkdir(parents=True)
        pdf=b'%PDF-'+name.encode();png=b'\x89PNG\r\n\x1a\n'+name.encode()
        (folder/'Study_Guide.pdf').write_bytes(pdf);(folder/'page-0001.png').write_bytes(png)
        report={'pdf_sha256':hashlib.sha256(pdf).hexdigest(),'cache_key':name,
            'page_sha256':{'page-0001.png':hashlib.sha256(png).hexdigest()},'contact_sheets':[]}
        (folder/'render-report.json').write_text(json.dumps(report))
    report.update(pdf_name='current/Study_Guide.pdf',structure_pass=True,geometry_issue_pages=0)
    (render/'render_report.json').write_text(json.dumps(report))
    return assets


def test_only_old_generated_pdf_and_verified_rasters_removed(tmp_path):
    assets=fixture(tmp_path);(tmp_path/'MyGuide.docx').write_bytes(b'personal')
    report=compact_course(assets,apply=True)
    assert report['files']==3
    assert (assets/'render/current/Study_Guide.pdf').exists()
    assert not (assets/'render/old/Study_Guide.pdf').exists()
    assert (tmp_path/'MyGuide.docx').read_bytes()==b'personal'
    assert json.loads((assets/'render/render_report.json').read_text())['raster_cache_retained'] is False


def test_changed_pdf_or_raster_is_retained(tmp_path):
    assets=fixture(tmp_path)
    old=assets/'render/old';(old/'Study_Guide.pdf').write_bytes(b'personal PDF annotation')
    current=assets/'render/current';(current/'page-0001.png').write_bytes(b'edited image')
    report=compact_course(assets,apply=True)
    assert report['warnings']
    assert (old/'Study_Guide.pdf').read_bytes()==b'personal PDF annotation'
    assert (current/'page-0001.png').read_bytes()==b'edited image'


def test_no_valid_current_pdf_means_no_old_pdf_deletion(tmp_path):
    assets=fixture(tmp_path);(assets/'render/current/Study_Guide.pdf').unlink()
    compact_course(assets,apply=True)
    assert (assets/'render/old/Study_Guide.pdf').exists()


def test_preview_keeps_all_bytes(tmp_path):
    assets=fixture(tmp_path);before={str(p):p.read_bytes() for p in assets.rglob('*') if p.is_file()}
    report=compact_course(assets)
    assert report['applied'] is False
    for path,value in before.items():assert Path(path).read_bytes()==value
