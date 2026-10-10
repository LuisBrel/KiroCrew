import json
from pathlib import Path
import pytest
from tests.host_caps import symlink_to
from tools import release_retention as retention
from tools import release_bundle as bundle
from tools.compact_render_evidence import compact_course
from tools.reproducible_build import digest
from tests.test_render_compaction import fixture


def test_release_cleanup_requires_exact_current_document_and_pdf(tmp_path):
    assets=fixture(tmp_path);docx=tmp_path/'Study_Guide.docx';docx.write_bytes(b'owned template')
    pointer=assets/'render/render_report.json';report=json.loads(pointer.read_text())
    report['docx_sha256']=digest(docx);pointer.write_text(json.dumps(report))
    expected_docx=report['docx_sha256'];expected_pdf=report['pdf_sha256']
    docx.write_bytes(b'personal changed copy')
    with pytest.raises(ValueError,match='changed'):
        compact_course(assets,apply=True,expected_docx_sha256=expected_docx,expected_pdf_sha256=expected_pdf)
    assert (assets/'render/current/page-0001.png').is_file()
    assert (assets/'render/old/Study_Guide.pdf').is_file()
    docx.write_bytes(b'owned template')
    result=compact_course(assets,apply=True,expected_docx_sha256=expected_docx,expected_pdf_sha256=expected_pdf)
    assert result['files']==3
    assert (assets/'render/current/Study_Guide.pdf').is_file()
    assert docx.read_bytes()==b'owned template'


@pytest.mark.parametrize("slug", ["../outside", "/tmp/elsewhere", "course/other", None, []])
def test_arbitrary_course_paths_are_rejected(tmp_path,slug):
    with pytest.raises(ValueError):retention.compact_release_caches(tmp_path,[{'course':slug}])


def test_compaction_failure_is_visible_and_does_not_remove_files(tmp_path,monkeypatch):
    root=tmp_path/'output/course/assets/render';root.mkdir(parents=True)
    proof=root/'user-image.png';proof.write_bytes(b'keep')
    def blocked(*args,**kwargs):raise ValueError('Source changed')
    monkeypatch.setattr(retention,'compact_course',blocked)
    result=retention.compact_release_caches(tmp_path,[{'course':'course','docx_sha256':'a'*64,'pdf_sha256':'b'*64}])
    assert result['warnings_present'] and result['files']==0
    assert proof.read_bytes()==b'keep'


def test_symlink_escape_is_rejected(tmp_path):
    (tmp_path/'output').mkdir();elsewhere=tmp_path/'outside';elsewhere.mkdir()
    symlink_to(tmp_path/'output/course', elsewhere, target_is_directory=True)
    with pytest.raises(ValueError,match='escapes'):
        retention.compact_release_caches(tmp_path,[{'course':'course'}])
