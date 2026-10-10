import hashlib,io,json,tarfile
from pathlib import Path
import pytest
from tools.compact_preserved_archives import compact


def fixture(tmp_path,changed=False):
    files={'learning-protocol/output/demo/assets/render/old/page-0001.png':b'\x89PNG\r\n\x1a\nobsolete',
           'learning-protocol/output/demo/assets/render/old/Study_Guide.pdf':b'%PDF-preserved',
           'learning-protocol/output/demo/assets/render/old/render-report.json':b'{}',
           'learning-protocol/input/original.pdf':b'%PDF-unique-source',
           'personal/notes.docx':b'personal annotations'}
    for n in (1,2):
        archive=tmp_path/f'old-{n}.tar.gz';records=[]
        with tarfile.open(archive,'w:gz') as out:
            for name,data in files.items():
                info=tarfile.TarInfo(name);info.size=len(data);out.addfile(info,io.BytesIO(data))
                records.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        manifest={'files':records,'archive_verified':True,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'commit':'abc'}
        if changed:manifest['files'][-1]['sha256']='0'*64
        archive.with_suffix('.manifest.json').write_text(json.dumps(manifest))
    return files


def test_preserves_every_non_raster_and_deduplicates(tmp_path):
    files=fixture(tmp_path);report=compact(tmp_path,apply=True)
    assert report['unique_source_or_personal_files_deleted']==0
    assert report['discarded_generated_rasters']==2 and report['unique_preserved_objects']==4
    with tarfile.open(tmp_path/report['replacement_file']) as archive:
        record=json.load(archive.extractfile('PRESERVATION_MANIFEST.json'))
        for row in record['retained']:
            assert archive.extractfile('objects/'+row['sha256']).read()==files[row['path']]
    assert not (tmp_path/'old-1.tar.gz').exists()


def test_bad_hash_never_deletes_original_archives(tmp_path):
    fixture(tmp_path,changed=True)
    with pytest.raises(ValueError):compact(tmp_path,apply=True)
    assert (tmp_path/'old-1.tar.gz').exists() and (tmp_path/'old-2.tar.gz').exists()
    assert not (tmp_path/'preserved-objects-v1.tar.gz').exists()


def test_dry_run_is_read_only(tmp_path):
    fixture(tmp_path);report=compact(tmp_path)
    assert report['applied'] is False
    assert len(list(tmp_path.glob('*.tar.gz')))==2
