"""Single fail-closed rendering path with toolchain-aware cache and receipts."""
from __future__ import annotations
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from filelock import FileLock
from tools.reproducible_build import digest, renderer_identity, key


def store(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.stem, suffix='.json', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2); stream.write('\n')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary): os.unlink(temporary)


def evidence_errors(report: dict, *, docx_hash: str, assets: Path,
                    verify_toolchain: bool = True, root: Path | None = None) -> list[str]:
    """Malformed receipts fail as explicit errors; counts match the actual PDF."""
    if not isinstance(report, dict):
        return ['Render evidence must be an object']
    errors = []
    if report.get('docx_sha256') != docx_hash:
        errors.append('Render evidence is stale for the document')
    geometry = report.get('geometry_issue_pages')
    if type(geometry) is not int or geometry != 0:
        errors.append('Rendered page geometry did not pass')
    if report.get('structure_pass') is not True:
        errors.append('Rendered document structure did not pass')
    pages = report.get('pages')
    if type(pages) is not int or pages < 1:
        errors.append('Missing rendered page count')
    if 'page_count' in report and (type(report['page_count']) is not int or report['page_count'] != pages):
        errors.append('Rendered page count fields disagree')
    if 'page_geometry_issues' in report and (not isinstance(report['page_geometry_issues'], list)
                                           or len(report['page_geometry_issues']) != geometry):
        errors.append('Rendered geometry counts disagree with their findings')
    relative = report.get('pdf_name')
    valid_path = (isinstance(relative, str) and bool(relative) and not Path(relative).is_absolute()
                  and '..' not in Path(relative).parts and '\\' not in relative
                  and ':' not in relative and not any(ord(char) < 32 for char in relative)
                  and Path(relative).suffix.lower() == '.pdf')
    if not valid_path:
        errors.append('PDF evidence needs a confined relative PDF path')
    else:
        try:
            render_root = (Path(assets) / 'render').resolve()
            candidate = (render_root / relative).resolve()
            candidate.relative_to(render_root)
            if not candidate.is_file() or digest(candidate) != report.get('pdf_sha256'):
                errors.append('Missing or changed rendered PDF')
            else:
                import pymupdf as fitz
                with fitz.open(candidate) as document:
                    if document.needs_pass or document.page_count != pages:
                        errors.append('Rendered page count does not match the actual readable PDF')
        except (OSError, ValueError, TypeError, RuntimeError, ImportError) as exc:
            errors.append('Cannot verify rendered PDF: ' + type(exc).__name__)
    identity = report.get('toolchain')
    try:
        valid_identity = isinstance(identity, dict) and key(identity) == report.get('toolchain_sha256')
    except (TypeError, ValueError):
        valid_identity = False
    if not valid_identity:
        errors.append('Missing or changed rendering toolchain record')
    elif verify_toolchain:
        try:
            kwargs = {'root': root} if root else {}
            current = renderer_identity(report['renderer_executable'], identity['dpi'], **kwargs)
            if key(current) != key(identity):
                errors.append('Renderer or build environment changed; render again')
        except (KeyError, OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
            errors.append('Cannot verify current renderer identity: ' + type(exc).__name__)
    return errors


def render_course(slug: str, office: str, dpi: int = 110, *, root: Path) -> dict:
    import pymupdf as fitz
    from PIL import Image, ImageDraw
    from tools.render_profile import initialize_profile
    from tools.release_checks import inspect_docx
    if not re.fullmatch(r'[A-Za-z0-9_-]+', slug): raise ValueError('Invalid course slug')
    if type(dpi) is not int or not 72 <= dpi <= 240: raise ValueError('Review DPI must be 72–240')
    root = root.resolve(); docx = root/'output'/slug/'Study_Guide.docx'
    if not docx.is_file(): raise FileNotFoundError(docx)
    assets = docx.parent/'assets'; assets.mkdir(parents=True, exist_ok=True)
    identity = renderer_identity(office, dpi, root)
    doc_hash, context_hash = digest(docx), key(identity)
    cache_key = key({'docx': doc_hash, 'toolchain': context_hash})[:32]
    target = assets/'render'/cache_key; target.mkdir(parents=True, exist_ok=True)
    pdf = target/'Study_Guide.pdf'
    with FileLock(str(assets/'render.lock'), timeout=30):
        old_file = target/'render-report.json'
        try:
            old = json.loads(old_file.read_text()) if old_file.is_file() else {}
        except (ValueError, UnicodeError):
            old = {}
        if not isinstance(old, dict):
            old = {}
        old_page_hashes = old.get('page_sha256')
        if not isinstance(old_page_hashes, dict):
            old_page_hashes = {}
        reusable = pdf.is_file() and old.get('docx_sha256') == doc_hash and old.get('toolchain_sha256') == context_hash and old.get('pdf_sha256') == digest(pdf)
        if not reusable:
            with tempfile.TemporaryDirectory(prefix='lp-render-', dir=assets) as work:
                work = Path(work); profile = work/'profile'; initialize_profile(profile)
                # An isolated HOME/profile avoids modifying Word or LibreOffice preferences.
                env = dict(os.environ, HOME=str(work), TMPDIR=str(work))
                result = subprocess.run([office, '-env:UserInstallation='+profile.as_uri(), '--headless',
                    '--convert-to', 'pdf', '--outdir', str(work), str(docx)], env=env,
                    capture_output=True, text=True, timeout=600)
                fresh = work/'Study_Guide.pdf'
                if result.returncode or not fresh.is_file(): raise RuntimeError('Rendering failed: '+(result.stdout+result.stderr)[-3000:])
                shutil.copy2(fresh, pdf)
        pages, geometry, page_hashes = [], [], {}
        with fitz.open(pdf) as document:
            for index, page in enumerate(document, 1):
                png = target/f'page-{index:04d}.png'
                if not reusable or not png.is_file() or old_page_hashes.get(png.name) != digest(png):
                    page.get_pixmap(matrix=fitz.Matrix(dpi/72, dpi/72), alpha=False).save(png)
                pages.append(png); page_hashes[png.name] = digest(png)
                outside = []
                for block in page.get_text('dict')['blocks']:
                    if block.get('type') == 1:
                        r = fitz.Rect(block['bbox'])
                        if not (page.rect + (-1,-1,1,1)).contains(r): outside.append('[image outside page]')
                    for line in block.get('lines', []):
                        for span in line.get('spans', []):
                            r = fitz.Rect(span['bbox'])
                            if r.x0 < -1 or r.y0 < -1 or r.x1 > page.rect.width+1 or r.y1 > page.rect.height+1:
                                outside.append(span.get('text','')[:100])
                replacements = page.get_text().count('\ufffd')
                if outside or replacements: geometry.append({'page': index, 'out_of_page': outside, 'replacement_characters': replacements})
        if digest(docx) != doc_hash: raise RuntimeError('Document changed during rendering; evidence not published')
        sheets = []
        for start in range(0, len(pages), 12):
            sheet = Image.new('RGB', (1500,2240), '#DDD9D3'); draw = ImageDraw.Draw(sheet)
            for i, png in enumerate(pages[start:start+12]):
                with Image.open(png) as source:
                    image = source.copy(); image.thumbnail((476,520))
                x,y = 12+(i%3)*500,28+(i//3)*560
                sheet.paste(image,(x,y)); draw.text((x,y-20),f'Page {start+i+1}',fill='black')
            out = target/f'overview-{start+1:04d}-{min(start+12,len(pages)):04d}.png'
            sheet.save(out); sheets.append(out.name)
        structure = inspect_docx(docx)
        report = {'schema_version':2, 'course':slug, 'docx_sha256':doc_hash, 'pdf_sha256':digest(pdf),
            'renderer_executable':str(Path(office).resolve()), 'renderer':identity['renderer_version'],
            'toolchain':identity, 'toolchain_sha256':context_hash, 'cache_key':cache_key,
            'page_count':len(pages), 'pages':len(pages), 'dpi':dpi, 'page_images':[p.name for p in pages],
            'page_sha256':page_hashes, 'contact_sheets':sheets, 'contact_sheet_sha256':{name:digest(target/name) for name in sheets}, 'raster_cache_retained':True, 'document_structure':structure,
            'structure_pass':structure['pass'], 'geometry_issue_pages':len(geometry), 'page_geometry_issues':geometry,
            'all_pages_rasterized':True, 'visual_review':{'status':'pending','reviewed_pages':[]}}
        store(target/'render-report.json',report)
        pointer = {**report, 'pdf_name':str(pdf.relative_to(assets/'render')),
                   'page_images':[str(p.relative_to(assets/'render')) for p in pages], 'visual_review_status':'pending'}
        store(assets/'render/render_report.json',pointer)
        store(assets/'latest-render.json',{'relative_directory':str(target.relative_to(docx.parent)), 'docx_sha256':doc_hash, 'page_count':len(pages)})
    print(json.dumps({'course':slug,'pages':len(pages),'structure_pass':structure['pass'],
                      'geometry_issue_pages':len(geometry),'directory':str(target)}), flush=True)
    return report
