"""Stable DOCX packaging and explicit build/render provenance.

The verified guarantee is repeatable DOCX bytes under the same locked toolchain.
PDF layout depends on the recorded office renderer and font environment. Fonts
are fingerprinted in place; this module never bundles or redistributes them.
"""
from __future__ import annotations
from datetime import datetime, timezone
from importlib import metadata
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import zipfile
import zlib
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'reproducible-docx-v1'
PACKAGES = ('python-docx','python-pptx','PyMuPDF','pypdf','lxml','sympy','Pillow',
            'matplotlib','numpy','filelock','jsonschema','PyYAML')
DEFAULT_EPOCH = 946684800  # 2000-01-01 UTC; a declared packaging convention.


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()


def key(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',',':')).encode()).hexdigest()


def normalize_docx(path: Path, epoch: int | None = None) -> None:
    """Canonicalize generated packaging, not user-authored prose or layout."""
    path = Path(path)
    epoch = int(os.environ.get('SOURCE_DATE_EPOCH', DEFAULT_EPOCH)) if epoch is None else epoch
    dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
    if not 1980 <= dt.year <= 2107: raise ValueError('DOCX timestamp must fit ZIP years 1980–2107')
    timestamp = dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    with zipfile.ZipFile(path) as archive:
        if archive.testzip(): raise ValueError('Corrupt input DOCX')
        if len(archive.namelist()) != len(set(archive.namelist())): raise ValueError('Duplicate DOCX members')
        parts = {name: archive.read(name) for name in archive.namelist()}
    if 'docProps/core.xml' in parts:
        parser = etree.XMLParser(resolve_entities=False, no_network=True)
        core = etree.fromstring(parts['docProps/core.xml'], parser)
        for field in ('created','modified'):
            element = core.find('{http://purl.org/dc/terms/}'+field)
            if element is not None: element.text = timestamp
        modified = core.find('{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}lastModifiedBy')
        if modified is not None: modified.text = 'Learning Protocol'
        parts['docProps/core.xml'] = etree.tostring(core, xml_declaration=True, encoding='UTF-8', standalone=True)
    fd, tmp = tempfile.mkstemp(prefix='docx-', suffix='.building', dir=path.parent)
    os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
            for name in sorted(parts):
                info = zipfile.ZipInfo(name, date_time=(dt.year,dt.month,dt.day,dt.hour,dt.minute,dt.second//2*2))
                info.create_system=3; info.external_attr=0o100644<<16
                info.compress_type=zipfile.ZIP_DEFLATED
                archive.writestr(info,parts[name],compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def figure_font(bold: bool = False) -> Path:
    import matplotlib
    path=Path(matplotlib.get_data_path())/'fonts/ttf'/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    if not path.is_file(): raise FileNotFoundError('Locked figure font unavailable')
    return path


def environment(root: Path = ROOT) -> dict:
    versions={}
    for name in PACKAGES:
        try: versions[name]=metadata.version(name)
        except metadata.PackageNotFoundError: versions[name]='missing'
    root=Path(root)
    return {'profile':VERSION,'python':platform.python_version(),'implementation':platform.python_implementation(),
            'system':platform.system(),'machine':platform.machine(),'zlib':zlib.ZLIB_RUNTIME_VERSION,
            'packages':versions,'lock_sha256':digest(root/'uv.lock') if (root/'uv.lock').is_file() else None,
            'pyproject_sha256':digest(root/'pyproject.toml') if (root/'pyproject.toml').is_file() else None,
            'figure_fonts':{'regular':digest(figure_font()),'bold':digest(figure_font(True))},
            'source_date_epoch':int(os.environ.get('SOURCE_DATE_EPOCH',DEFAULT_EPOCH))}


def renderer_identity(office: str, dpi: int = 110, root: Path = ROOT) -> dict:
    if type(dpi) is not int or not 72 <= dpi <= 240:
        raise ValueError('Review DPI must be an integer from 72 to 240')
    from tools.render_profile import PROFILE_VERSION, FONT_SUBSTITUTIONS
    executable=Path(office).expanduser().resolve()
    if not executable.is_file(): raise FileNotFoundError('Renderer executable missing: '+str(executable))
    version=subprocess.run([str(executable),'--version'],capture_output=True,text=True,timeout=20,check=True).stdout.strip()
    if not version: raise ValueError('Renderer did not report a version')
    # Record fonts that can satisfy the declared body/code/math families. Never copy font bytes.
    roots=[executable.parent.parent/'Resources/fonts',executable.parent.parent/'share/fonts',
           Path('/usr/share/fonts/truetype'),Path('/Library/Fonts'),Path.home()/'Library/Fonts',
           Path('/Applications/Microsoft Word.app/Contents/Resources/DFonts')]
    fonts={}
    wanted=re.compile(r'(carlito|liberation|aptos|dejavu|opensymbol|cambria|stix)',re.I)
    for index,directory in enumerate(roots):
        if directory.is_dir():
            for path in sorted(directory.rglob('*')):
                if path.is_file() and path.suffix.lower() in {'.ttf','.otf','.ttc'} and wanted.search(path.name):
                    fonts[str(index)+'/'+path.relative_to(directory).as_posix()]=digest(path)
    modules={}
    for name in ('reproducible_build.py','render_pipeline.py','render_profile.py','release_checks.py'):
        path=Path(root)/'tools'/name
        if path.is_file(): modules[name]=digest(path)
    return {'renderer_version':version,'renderer_binary_sha256':digest(executable),
            'profile':PROFILE_VERSION,'font_substitutions':FONT_SUBSTITUTIONS,'font_files':fonts,
            'dpi':dpi,'environment':environment(root),'render_modules':modules,
            'layout_scope':'Renderer and available relevant fonts recorded; not a cross-OS pixel-identity guarantee.'}


if __name__=='__main__':
    print(json.dumps(environment(),indent=2))
