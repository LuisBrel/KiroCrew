import hashlib
import json
import os
from pathlib import Path
import subprocess
import pytest
from tests.host_caps import symlink_to
from tools.repository_budget import inspect,forbidden
from tools.prune_render_cache import plan,apply


def repo(tmp_path):
    subprocess.run(['git','init','-q',str(tmp_path)],check=True)
    source=tmp_path/'learning-protocol';source.mkdir()
    (source/'small.py').write_text('x = 1\n')
    subprocess.run(['git','-C',str(tmp_path),'add','.'],check=True)
    return {'max_file_bytes':64,'max_total_bytes':100,'reviewed_large_files':{}}


def test_small_source_passes_and_live_growth_fails(tmp_path):
    policy=repo(tmp_path)
    assert inspect(tmp_path,policy)['passed']
    (tmp_path/'learning-protocol/small.py').write_text('x'*65)
    assert not inspect(tmp_path,policy)['passed']


def test_forced_generated_file_is_rejected_even_if_small(tmp_path):
    policy=repo(tmp_path);folder=tmp_path/'learning-protocol/output';folder.mkdir()
    (folder/'report.txt').write_text('generated')
    subprocess.run(['git','-C',str(tmp_path),'add','-f','.'],check=True)
    assert any('artifact staged' in e for e in inspect(tmp_path,policy)['errors'])


def test_total_budget_and_explicit_exception(tmp_path):
    policy=repo(tmp_path);name='learning-protocol/small.py'
    (tmp_path/name).write_text('x'*80)
    policy['reviewed_large_files']={name:{'max_bytes':80}}
    assert inspect(tmp_path,policy)['passed']
    policy['max_total_bytes']=79
    assert not inspect(tmp_path,policy)['passed']


@pytest.mark.parametrize('name',['learning-protocol/output/x.html','learning-protocol/workspaces/user.json',
    'learning-protocol/.venv/lib.py','learning-protocol/model.safetensors','learning-protocol/backup.zip'])
def test_forbidden_data(name):assert forbidden(name)


def test_source_fixture_and_output_readme_are_not_blanket_blocked():
    assert not forbidden('learning-protocol/output/README.md')
    assert not forbidden('skills/study-pack/tests/fixtures/path-first-course/output/old-output.txt')


def renders(tmp_path):
    output=tmp_path/'output';assets=output/'course/assets';base=assets/'render';base.mkdir(parents=True)
    for index,char in enumerate('abc'):
        folder=base/(char*32);folder.mkdir();image=folder/'page-0001.png';image.write_bytes(b'generated raster '+char.encode())
        (folder/'Study_Guide.pdf').write_bytes(b'preserve this original render')
        report=folder/'render-report.json'
        report.write_text(json.dumps({'schema_version':2,'course':'course','cache_key':folder.name,
            'document_structure':{'pass':True},'docx_sha256':char*64,'page_images':[image.name],
            'page_sha256':{image.name:hashlib.sha256(image.read_bytes()).hexdigest()}}))
        os.utime(report,(100+index,100+index))
    (assets/'latest-render.json').write_text(json.dumps({'relative_directory':'assets/render/'+('c'*32)}))
    return output,base


def test_only_old_unchanged_rasters_removed_and_pdf_preserved(tmp_path):
    output,base=renders(tmp_path);record=plan(output)
    assert record['files']==1
    report=apply(output,record);assert report['removed_files']==1
    assert not (base/('a'*32)/'page-0001.png').exists()
    for char in 'bc':assert (base/(char*32)/'page-0001.png').exists()
    for char in 'abc':assert (base/(char*32)/'Study_Guide.pdf').exists()


def test_changed_page_and_changed_latest_are_preserved(tmp_path):
    output,base=renders(tmp_path);page=base/('a'*32)/'page-0001.png'
    page.write_bytes(b'my edited page')
    assert plan(output)['files']==0
    output2,base2=renders(tmp_path/'other');record=plan(output2)
    (base2.parent/'latest-render.json').write_text('{}')
    with pytest.raises(ValueError):apply(output2,record)
    assert (base2/('a'*32)/'page-0001.png').exists()


def test_reviewed_old_snapshot_and_symlink_are_protected(tmp_path):
    output,base=renders(tmp_path)
    (base.parent/'visual_review.json').write_text(json.dumps({'docx_sha256':'a'*64}))
    assert plan(output)['files']==0
    (base.parent/'visual_review.json').unlink()
    image=base/('a'*32)/'page-0001.png';image.unlink()
    source=tmp_path/'my-page.png';source.write_bytes(b'personal')
    symlink_to(image, source)
    assert plan(output)['files']==0 and source.read_bytes()==b'personal'
