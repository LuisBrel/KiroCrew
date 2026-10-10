from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import sys
import zipfile
import pytest

SCRIPTS=Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0,str(SCRIPTS))
from safe_archive import MANIFEST, build, canonical, verify
from test_apple import valid_summary


def source(tmp_path):
    root=tmp_path/'source'; root.mkdir()
    (root/'README.md').write_text('Test source package.\n')
    return root


def test_source_archive_is_deterministic_and_never_claims_runtime_tests(tmp_path):
    root=source(tmp_path)
    first=build(root,tmp_path/'first'); second=build(root,tmp_path/'second')
    assert first['archive_sha256']==second['archive_sha256']
    assert first['scope']=='source_archive_integrity_only'
    assert first['runtime_verification']=='NOT_RUN_BY_PACKAGER'
    archive=tmp_path/'first'/first['archive']
    assert verify(archive)['files']==1
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read(MANIFEST))
        assert manifest['runtime_verification']=='NOT_RUN_BY_PACKAGER'
        assert 'generated_at' not in manifest


def test_nonempty_output_and_source_output_are_not_overwritten(tmp_path):
    root=source(tmp_path); output=tmp_path/'output';output.mkdir()
    (output/'existing.zip').write_bytes(b'preserve')
    with pytest.raises(ValueError,match='overwrite'): build(root,output)
    assert (output/'existing.zip').read_bytes()==b'preserve'
    with pytest.raises(ValueError,match='In-tree'): build(root,root/'generated')


def test_extra_or_modified_payload_does_not_verify(tmp_path):
    root=source(tmp_path);report=build(root,tmp_path/'out');original=tmp_path/'out'/report['archive']
    for kind in ['changed','extra']:
        target=tmp_path/f'{kind}.zip'
        with zipfile.ZipFile(original) as old,zipfile.ZipFile(target,'w') as new:
            for info in old.infolist():
                data=old.read(info.filename)
                if kind=='changed' and info.filename.endswith('README.md'): data=b'tampered'
                new.writestr(info,data)
            if kind=='extra':new.writestr('apple-protocol-dormant/unlisted.txt','unlisted')
        with pytest.raises(ValueError):verify(target)


@pytest.mark.parametrize('name',['../escape','/apple-protocol-dormant/file','apple-protocol-dormant/../escape','apple-protocol-dormant//file','apple-protocol-dormant/./file','elsewhere/file','apple-protocol-dormant/.git/config','apple-protocol-dormant/a\\b'])
def test_ambiguous_archive_paths_are_rejected(name):
    with pytest.raises(ValueError): canonical(name)


def test_empty_and_unrecognized_archives_fail(tmp_path):
    empty=tmp_path/'empty.zip'
    with zipfile.ZipFile(empty,'w'):pass
    with pytest.raises(ValueError):verify(empty)


def test_source_symlinks_are_not_followed(tmp_path):
    root=source(tmp_path);outside=tmp_path/'private.txt';outside.write_text('outside')
    (root/'alias').symlink_to(outside)
    with pytest.raises(ValueError):build(root,tmp_path/'out')
    assert outside.read_text()=='outside'


@pytest.mark.parametrize('summary',[{}, {'totalTestCount':0,'passedTests':0,'failedTests':0,'skippedTests':0},{'totalTestCount':3,'passedTests':2,'failedTests':1,'skippedTests':0},{'totalTestCount':3,'passedTests':2,'failedTests':0,'skippedTests':1}])
def test_native_zero_failed_or_skipped_tests_cannot_pass(summary):
    assert not valid_summary(summary)


def test_native_nonempty_all_passing_summary():
    assert valid_summary({'totalTestCount':3,'passedTests':3,'failedTests':0,'skippedTests':0})


@pytest.mark.parametrize('name',['.env','.env.production','production.env','.npmrc','signing.p12','private.key','old-delivery.zip'])
def test_credential_material_and_nested_deliveries_are_rejected(tmp_path,name):
    root=source(tmp_path); (root/name).write_text('sensitive or unreviewed')
    with pytest.raises(ValueError,match='not source content'):
        build(root,tmp_path/'out')
    assert not (tmp_path/'out').exists()


def test_example_environment_without_secrets_can_be_packaged(tmp_path):
    root=source(tmp_path); (root/'.env.example').write_text('MODE=simulation\n')
    assert build(root,tmp_path/'out')['files']==2
