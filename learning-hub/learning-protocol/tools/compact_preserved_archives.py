"""Compact retired backups without losing unique non-render content.

Explicit --apply only. Read every archived member, verify its recorded hash, drop
only generated page/contact PNGs with a retained same-directory PDF and report,
and deduplicate retained bytes by SHA-256. Verify the replacement before unlinking
old archives. Never extract links or execute archived files.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.reproducible_build import digest

RASTER=re.compile(r'^(?:page-\d{1,6}|overview-\d{1,6}-\d{1,6})\.png$')
MAX_MEMBER=512*1024*1024


def checked_name(name):
    path=PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError('Unsafe archived name')
    return path


def compact(directory, *, apply=False):
    if Path(directory).is_symlink():raise ValueError('Archive directory must not be a symlink')
    directory=Path(directory).resolve();archives=sorted(directory.glob('*.tar.gz'))
    archives=[p for p in archives if not p.name.startswith('preserved-objects-')]
    if not archives:return {'applied':False,'archives':0,'reclaimed_bytes':0}
    sources=[]
    for archive in archives:
        manifest=archive.with_suffix('.manifest.json')
        if archive.is_symlink() or manifest.is_symlink() or not manifest.is_file():raise ValueError('Missing archive receipt')
        receipt=json.loads(manifest.read_text())
        if not receipt.get('archive_verified') or digest(archive)!=receipt.get('archive_sha256'):
            raise ValueError('Archive changed after preservation: '+archive.name)
        records={r['path']:r for r in receipt['files']}
        if len(records)!=len(receipt['files']):raise ValueError('Duplicate manifest paths')
        sources.append((archive,receipt,records))
    if not apply:return {'applied':False,'archives':len(sources),'source_bytes':sum(p.stat().st_size for p,_,_ in sources)}
    target=directory/'preserved-objects-v1.tar.gz'
    if target.exists():raise FileExistsError('Never replace an existing preservation archive')
    temp=target.with_suffix('.building');objects=set();paths=[];discarded=[]
    before=sum(p.stat().st_size for p,_,_ in sources)
    try:
        with tarfile.open(temp,'x:gz',compresslevel=6) as output:
            for archive,receipt,records in sources:
                with tarfile.open(archive,'r:gz') as source:
                    observed=set()
                    for member in source:
                        name=checked_name(member.name);key=str(name)
                        if key not in records or key in observed:raise ValueError('Unmanifested or repeated member')
                        observed.add(key);expected=records[key]
                        record={'archive':archive.name,'path':key}
                        if member.issym():
                            if expected.get('symlink')!=member.linkname:raise ValueError('Changed link')
                            paths.append({**record,'symlink':member.linkname});continue
                        if not member.isfile() or member.size>MAX_MEMBER or member.size!=expected.get('bytes'):
                            raise ValueError('Unsafe or changed archive member')
                        data=source.extractfile(member).read();sha=hashlib.sha256(data).hexdigest()
                        if sha!=expected.get('sha256'):raise ValueError('Changed archived content: '+key)
                        derived=('output' in name.parts and 'render' in name.parts and RASTER.fullmatch(name.name)
                            and str(name.parent/'Study_Guide.pdf') in records
                            and str(name.parent/'render-report.json') in records)
                        if derived:
                            if not data.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Raster is not a PNG')
                            discarded.append({**record,'sha256':sha,'bytes':len(data),
                                'basis':'Generated raster; original PDF and report preserved.'})
                        else:
                            paths.append({**record,'sha256':sha,'bytes':len(data),'mode':member.mode})
                            if sha not in objects:
                                entry=tarfile.TarInfo('objects/'+sha);entry.size=len(data)
                                entry.mode=0o600;entry.mtime=0;output.addfile(entry,io.BytesIO(data));objects.add(sha)
                    if observed!=set(records):raise ValueError('Archive missing manifest entries')
            manifest={'version':1,'source_archives':[{'name':p.name,'sha256':r['archive_sha256'],'commit':r['commit']} for p,r,_ in sources],
                'retained':paths,'discarded_rasters':discarded,'policy':'All non-render source bytes preserved and deduplicated. Symlinks recorded, never followed.'}
            raw=json.dumps(manifest,ensure_ascii=False,separators=(',',':')).encode()
            info=tarfile.TarInfo('PRESERVATION_MANIFEST.json');info.size=len(raw);info.mode=0o600
            output.addfile(info,io.BytesIO(raw))
        verified=set()
        with tarfile.open(temp,'r:gz') as archive:
            for member in archive:
                if member.name=='PRESERVATION_MANIFEST.json':
                    if json.load(archive.extractfile(member))!=manifest:raise ValueError('Manifest round-trip failed')
                else:
                    sha=member.name.removeprefix('objects/')
                    if not re.fullmatch('[a-f0-9]{64}',sha):raise ValueError('Unexpected object name')
                    if hashlib.sha256(archive.extractfile(member).read()).hexdigest()!=sha:
                        raise ValueError('Replacement archive readback failed')
                    verified.add(sha)
        if verified!=objects:raise ValueError('Replacement archive lost an object')
        for archive,receipt,_ in sources:
            if digest(archive)!=receipt['archive_sha256']:raise ValueError('Source archive changed during compaction')
        temp.rename(target)
        report={'applied':True,'archives_compacted':len(sources),'old_bytes':before,'new_bytes':target.stat().st_size,
            'reclaimed_bytes':before-target.stat().st_size,'retained_paths':len(paths),'unique_preserved_objects':len(objects),
            'discarded_generated_rasters':len(discarded),'replacement_sha256':digest(target),
            'replacement_file':target.name,'all_retained_objects_readback_verified':True,'unique_source_or_personal_files_deleted':0}
        receipt_path=directory/'COMPACTION_RECEIPT.json'
        receipt_path.write_text(json.dumps(report,indent=2)+'\n')
        for archive,_,_ in sources:archive.unlink()
        return report
    finally:temp.unlink(missing_ok=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--apply',action='store_true')
    a=p.parse_args();print(json.dumps(compact(a.directory,apply=a.apply),indent=2))
