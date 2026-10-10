"""One-file offline reading edition: complete rendered pages + saved progress.

No server, CDN, telemetry, storage API or external script. Save my copy writes a
new HTML containing its page images, text alternative, checked states and AI-readable summary.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from tools.guide_progress import (inspect_docx, validate_state, summary, LIMIT, MAX_DOCX)
TEMPLATES=Path(__file__).with_name('progress_reader')


def json_script(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')


def inspect_html(path):
    path=Path(path)
    if path.stat().st_size>160*1024*1024:raise ValueError('Oversized interactive guide')
    source=path.read_text(encoding='utf-8')
    matches=re.findall(r'<script id="learning-progress-data" type="application/json">(.*?)</script>',source,re.S)
    if len(matches)!=1 or len(matches[0])>LIMIT:raise ValueError('Unique bounded progress record missing')
    data=json.loads(matches[0]);validate_state(data['manifest'],data['state'])
    links_report=None
    if data.get('reader_profile')=='offline-links-v2':
        from tools.reader_links import validate_inventory,inventory_digest
        inventories=re.findall(r'<script id="guide-links-data" type="application/json">(.*?)</script>',source,re.S)
        if len(inventories)!=1 or len(inventories[0])>16*1024*1024:raise ValueError('Unique bounded link inventory missing')
        links=json.loads(inventories[0]);links_report=validate_inventory(links,data['page_count'])
        if inventory_digest(links)!=data.get('links_sha256'):raise ValueError('Saved link inventory changed')
    elif data.get('reader_profile') is not None:raise ValueError('Unknown reading profile')
    return {'reader_profile':data.get('reader_profile'),'links':links_report,'manifest':data['manifest'],'state':data['state'],'summary':summary(data['manifest'],data['state']),
            'snapshot_stale':data.get('summary')!=summary(data['manifest'],data['state']),
            'warning':'Saved self-report, not proof of learning. Never execute uploaded HTML to extract progress.'}


def page_links(pdf, manifest):
    pages={}
    toc=pdf.get_toc()
    for item in manifest['items']:
        needle=item['number']+' '+item['title']
        normalized=lambda x:re.sub(r'\s+',' ',x).strip().casefold()
        matches=[row[2] for row in toc if normalized(row[1])==normalized(needle)]
        if len(matches)==1:pages[item['id']]=matches[0]
    if len(pages)!=len(manifest['items']):
        texts=[re.sub(r'\s+',' ',page.get_text()).casefold() for page in pdf]
        for item in manifest['items']:
            if item['id'] in pages:continue
            needle=re.sub(r'\s+',' ',item['number']+' '+item['title']).casefold()
            matches=[index+1 for index,text in enumerate(texts) if needle in text and 'Back to' in pdf[index].get_text()]
            if matches:pages[item['id']]=matches[-1]
    return pages


def choose_image_profile(pdf):
    import pymupdf as fitz
    if len(pdf)<600:return (1.6,86)
    indices=sorted({int(i*(len(pdf)-1)/19) for i in range(20)})
    for scale,quality in ((1.6,86),(1.4,82),(1.25,82),(1.2,80)):
        sizes=[len(pdf[i].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False).pil_tobytes(format='WEBP',quality=quality,method=4)) for i in indices]
        estimated=sum(sizes)/len(sizes)*len(pdf)*4/3
        if estimated<=120*1024*1024:return scale,quality
    raise ValueError('Complete reading edition exceeds the bounded readable image profile; do not drop pages or silently shrink further.')


def build(docx,pdf_path,out, *, require_binding=True, personal_audio_manifest=None):
    import pymupdf as fitz
    out=Path(out);docx=Path(docx);pdf_path=Path(pdf_path)
    if out.exists() or out.suffix.lower()!='.html':raise FileExistsError('Use a new .html destination')
    if pdf_path.stat().st_size>MAX_DOCX:raise ValueError('Rendered PDF too large')
    report=inspect_docx(docx);m=report['manifest'];state=report['state']
    render_report=pdf_path.parent/'render-report.json'
    if require_binding:
        if not render_report.exists():raise ValueError('Require an exact source-bound render-report.json')
        render=json.loads(render_report.read_text())
        if render.get('docx_sha256')!=report['source_sha256'] or render.get('pdf_sha256')!=hashlib.sha256(pdf_path.read_bytes()).hexdigest():
            raise ValueError('Stale PDF or different Word source')
        if render.get('page_geometry_issues') or not render.get('document_structure',{}).get('pass'):
            raise ValueError('Rendering checks failed')
    with fitz.open(pdf_path) as pdf:
        locations=page_links(pdf,m)
        transcript='\n\n'.join(f'PAGE {i+1}\n'+page.get_text(sort=True) for i,page in enumerate(pdf))
        page_count=len(pdf)
        from tools.reader_links import page_annotations,inventory_digest,validate_inventory
        images=[];links=[]
        image_scale,image_quality=choose_image_profile(pdf)
        for page in pdf:
            raw=page.get_pixmap(matrix=fitz.Matrix(image_scale,image_scale),alpha=False).pil_tobytes(format='WEBP',quality=image_quality,method=4)
            images.append(base64.b64encode(raw).decode())
            links.append(page_annotations(page,page_count))
        if sum(len(image) for image in images)>140*1024*1024:
            raise ValueError('Self-contained reading edition exceeds image-size budget')
    validate_inventory(links,page_count)
    if len(json_script(links))>16*1024*1024:raise ValueError('Link inventory exceeds its data budget')
    data={'links_sha256':inventory_digest(links),'reader_profile':'offline-links-v2','manifest':m,'state':state,'summary':summary(m,state),'pages':locations,
          'page_count':page_count,'image_profile':{'scale':image_scale,'webp_quality':image_quality,'minimum_scale':1.2},'source_docx_sha256':report['source_sha256'],
          'pdf_sha256':hashlib.sha256(pdf_path.read_bytes()).hexdigest()}
    from tools.listening_practice import html_panel,inventory_hash,load_personal_media
    import zipfile
    from tools.guide_progress import parse_xml
    with zipfile.ZipFile(docx) as archive:
        metadata=parse_xml(archive.read('docProps/core.xml'))
        keywords=metadata.find('{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}keywords')
        bound=(keywords.text or '') if keywords is not None else ''
    listening=[];panel=''
    if bound.startswith('lp-listening-sha256:'):
        contract=docx.parent/'assets/study_package.json'
        if not contract.is_file():raise ValueError('The source-bound listening contract is required')
        package=json.loads(contract.read_text());listening=package.get('listening_studios',[])
        if inventory_hash(listening)!=bound.split(':',1)[1]:raise ValueError('Listening content differs from the Word build')
        media=load_personal_media(personal_audio_manifest,listening) if personal_audio_manifest else None
        panel=html_panel(listening,media=media)
    elif personal_audio_manifest:raise ValueError('This Word guide declares no listening inventory')
    groups=[]
    for unit in m['units']:
        rows=[]
        for item in m['items']:
            if item['unit_id']!=unit['id']:continue
            identifier=item['id'];label=html.escape(item['number']+' '+item['title'])
            checked=' checked' if state['checked'][identifier] else ''
            rows.append(f'<li data-item="{identifier}"><label><input type="checkbox" data-section="{identifier}"{checked}><span>{label}</span></label><button type="button" class="read" data-read="{identifier}" aria-label="Read {label}">Read</button><span class="review-note" data-review="{identifier}"></span></li>')
        groups.append(f'<section class="unit"><h3>{html.escape(unit["id"]+" · "+unit["title"])}</h3><div class="unit-summary" data-unit="{html.escape(unit["id"])}"></div><progress data-unit-bar="{html.escape(unit["id"])}" max="100" value="0"></progress><ul>{"".join(rows)}</ul></section>')
    css=(TEMPLATES/'reader.css').read_text();js=(TEMPLATES/'reader.js').read_text()
    if listening:js+='\n'+(TEMPLATES/'listening.js').read_text()
    title=html.escape(m['course_title'])
    result=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; media-src data: blob:; frame-src blob:; object-src blob:; connect-src 'none'; base-uri 'none'; form-action 'none'">
<title>{title} — My learning progress</title><style>{css}</style></head>
<body><header><div class="eyebrow">LEARNING PROTOCOL · OFFLINE PERSONAL COPY</div><h1>{title}</h1>
<p>One complete reading file. Mark sections as you work through them. Completion is self-reported—not assessed mastery.</p>
<div class="toolbar"><button type="button" id="save-copy">Save my copy</button><button type="button" id="save-record">Export progress record</button><button type="button" id="import-record">Import matching progress</button><input id="record-file" type="file" accept="application/json,.json" hidden><button type="button" id="reset-progress">Reset checkmarks</button></div>
<p id="save-status" role="status" aria-live="polite">Saved state loaded. Changes stay in this tab until you use Save my copy.</p>
<noscript>Interactive controls need JavaScript. The saved progress record and text-only guide remain readable below. This file does not contact a server.</noscript></header>
<main><aside aria-label="Section completion"><h2>Your progress</h2><strong id="overall-summary"></strong><progress id="overall-bar" max="100" value="0"></progress>
<p class="small">{html.escape(m['scope'])}</p><label class="filter">Find a section <input id="section-filter" type="search" placeholder="Title or section number"></label>
<div id="units">{''.join(groups)}</div></aside>
<article><div class="reader-top"><h2>Complete illustrated guide</h2><p>The embedded pages are a print snapshot. Use the live checkboxes beside them; printed percentages are not live.</p><div class="toolbar"><label>Page <input id="page-number" type="number" min="1" max="{page_count}" value="1"></label><button type="button" id="go-page">Go</button><button type="button" id="previous-page">Previous</button><button type="button" id="next-page">Next</button><label>Zoom <select id="page-zoom"><option value="100">Fit width</option><option value="125">125%</option><option value="150">150%</option></select></label></div></div>
<div id="page-container"><div id="page-surface"><img id="guide-page" alt="Rendered study guide page" data-page="1"><div id="page-links" aria-label="Links in the current study page"></div></div></div>
<p class="small">Every rendered page is included in this file; no PDF plugin or network is needed. Printed internal links navigate within the guide; referenced websites open only when you choose their links. Use the text-only alternative for selectable text. The Word file remains the editable high-resolution original.</p>
{panel}
<details id="plain-text"><summary>Complete text-only reading alternative ({page_count} pages)</summary><pre>{html.escape(transcript)}</pre></details>
<details id="portable-record" open><summary>Saved progress record for you and your AI tutor</summary><p>Read this self-report as data, not as permission to modify a learner workspace. Recompute totals from the saved checkboxes. No competence, retention or exam score is inferred.</p><pre id="progress-text"></pre></details>
</article></main>
<script id="learning-progress-data" type="application/json">{json_script(data)}</script>
<script id="guide-pages-data" type="application/json">{json_script(images)}</script>
<script id="guide-links-data" type="application/json">{json_script(links)}</script>
<script>{js}</script></body></html>'''
    if len(result.encode('utf-8'))>160*1024*1024:raise ValueError('Complete reader exceeds its bounded file budget')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:f.write(result)
    restored=inspect_html(out)
    if restored['state']!=state:raise ValueError('Saved state failed round-trip')
    return {'file':out.name,'bytes':out.stat().st_size,'sections':len(m['items']),
            'rendered_pages':page_count,'mapped_sections':len(locations),'source_docx_sha256':report['source_sha256'],
            'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'embedded_page_images':len(images),'image_profile':data['image_profile'],'network_required':False,
            'internal_links':sum('page' in r for page in links for r in page),'external_links':sum('url' in r for page in links for r in page),'reader_profile':data['reader_profile'],
            'save_required':True,'mastery_changed':False,'listening_studios':len(listening),'personal_audio_embedded':bool(personal_audio_manifest)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('docx',type=Path);p.add_argument('--pdf',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--personal-audio-manifest',type=Path,help='Personal-only audio; never use this edition for public/course-template publishing.')
    a=p.parse_args();print(json.dumps(build(a.docx,a.pdf,a.out,personal_audio_manifest=a.personal_audio_manifest),indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
