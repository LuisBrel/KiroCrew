"""Portable, self-reported section completion; never updates learner mastery.

DOCX checkboxes are authoritative. Summary text is a refreshable snapshot.
The interactive HTML variant updates immediately and must be explicitly saved.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
import uuid
import zipfile
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
VERSION = 'learning-progress-v1'
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
      'w14': 'http://schemas.microsoft.com/office/word/2010/wordml',
      'lp': 'urn:learning-protocol:progress:v1'}
PART = 'customXml/learningProgress.xml'
MAX_DOCX = 100 * 1024 * 1024
MAX_EXPANDED = 256 * 1024 * 1024
LIMIT = 2 * 1024 * 1024
TRACK = 'lp:check:'
SUMMARY = 'lp:summary:'
STATUS = 'lp:state:'


def key(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def _semantic(value):
    if isinstance(value, dict):
        return {k: _semantic(v) for k, v in value.items()
                if k not in {'reading_views', 'source_refs', 'teaching_note_provenance'}}
    if isinstance(value, list): return [_semantic(v) for v in value]
    return value


def make_manifest(package):
    meta = package['meta']
    course_id = str(meta.get('course_code') or meta['course_name'])
    units, items = [], []
    for unit in package['units']:
        unit_id = str(unit['number'])
        units.append({'id': unit_id, 'title': str(unit['title'])})
        for section in unit['sections']:
            number = str(section['number'])
            items.append({'id': 'p_' + key([course_id, number])[:24],
                          'unit_id': unit_id, 'number': number, 'title': str(section['title']),
                          'content_sha256': key(_semantic(section))})
    manifest = {'version': VERSION, 'course_id': course_id, 'course_title': meta['course_name'],
                'units': units, 'items': items,
                'scope': 'Equally weighted main teaching sections only; reference banks, appendices and individual exercises are not separately counted. Completion is self-reported, not mastery.'}
    manifest['curriculum_sha256'] = key(manifest)
    validate_manifest(manifest)
    return manifest


def validate_manifest(m):
    if not isinstance(m, dict) or set(m) != {'version','course_id','course_title','units','items','scope','curriculum_sha256'} or m.get('version') != VERSION: raise ValueError('Unknown progress version or unexpected manifest fields')
    if not all(isinstance(m.get(k),str) and 0<len(m[k])<=2000 for k in ('course_id','course_title','scope')):raise ValueError('Invalid progress manifest labels')
    if not isinstance(m.get('course_id'), str) or not m['course_id']: raise ValueError('Course identity missing')
    if not isinstance(m.get('items'), list) or not 1 <= len(m['items']) <= 10000: raise ValueError('Invalid section inventory')
    if not isinstance(m.get('units'), list) or not m['units']: raise ValueError('Unit inventory missing')
    if any(not isinstance(u,dict) or set(u)!={'id','title'} or not all(isinstance(v,str) and 0<len(v)<=1000 for v in u.values()) for u in m['units']):raise ValueError('Invalid unit metadata')
    units = [u['id'] for u in m['units']]
    if len(units) != len(set(units)): raise ValueError('Duplicate unit ID')
    ids, numbers = [], []
    for item in m['items']:
        if set(item) != {'id', 'unit_id', 'number', 'title', 'content_sha256'}: raise ValueError('Invalid progress item fields')
        if not all(isinstance(v, str) and 0 < len(v) <= 1000 for v in item.values()): raise ValueError('Invalid section metadata')
        if item['unit_id'] not in units or not re.fullmatch(r'p_[a-f0-9]{24}', item['id']): raise ValueError('Invalid section ID or parent')
        if not re.fullmatch(r'[a-f0-9]{64}', item['content_sha256']): raise ValueError('Invalid section content binding')
        ids.append(item['id']); numbers.append(item['number'])
    if len(ids) != len(set(ids)) or len(numbers) != len(set(numbers)): raise ValueError('Duplicate section identity')
    if m.get('curriculum_sha256') != key({k: v for k, v in m.items() if k != 'curriculum_sha256'}):
        raise ValueError('Changed progress inventory')


def initial_state(m):
    return {'version': VERSION, 'course_id': m['course_id'], 'curriculum_sha256': m['curriculum_sha256'],
            'checked': {i['id']: False for i in m['items']}, 'needs_review': [], 'archived': []}


def validate_state(m, s):
    validate_manifest(m)
    if not isinstance(s, dict) or set(s) != {'version', 'course_id', 'curriculum_sha256', 'checked', 'needs_review', 'archived'}:
        raise ValueError('Unexpected progress state fields; no mastery or execution instructions allowed')
    if s['version'] != VERSION or s['course_id'] != m['course_id'] or s['curriculum_sha256'] != m['curriculum_sha256']:
        raise ValueError('Progress belongs to a different course or version')
    ids = {i['id'] for i in m['items']}
    if not isinstance(s['checked'], dict) or set(s['checked']) != ids or any(type(x) is not bool for x in s['checked'].values()):
        raise ValueError('Checkbox states must be complete explicit booleans')
    if not isinstance(s['needs_review'], list) or len(s['needs_review']) != len(set(s['needs_review'])) or not set(s['needs_review']) <= ids:
        raise ValueError('Invalid changed-section list')
    if any(s['checked'][i] for i in s['needs_review']): raise ValueError('Changed sections require review before completion')
    if not isinstance(s['archived'], list) or len(s['archived']) > 20000: raise ValueError('Invalid archived progress')
    for row in s['archived']:
        if not isinstance(row, dict) or set(row) != {'id','title','checked','content_sha256'} or type(row['checked']) is not bool:
            raise ValueError('Invalid archived section')
        if not all(isinstance(row[k], str) and len(row[k]) <= 1000 for k in ('id','title','content_sha256')):
            raise ValueError('Invalid archived labels')


def summary(m, s):
    validate_state(m, s)
    def counts(items):
        total = len(items); done = sum(s['checked'][i['id']] for i in items)
        return {'done': done, 'total': total, 'percent': math.floor(1000 * done / total + 0.5) / 10 if total else None}
    return {'overall': counts(m['items']), 'units': {u['id']: counts([i for i in m['items'] if i['unit_id'] == u['id']]) for u in m['units']},
            'needs_review': len(s['needs_review']), 'scope': m['scope'], 'mastery_changed': False}


def migrate(old_m, old_s, new_m):
    validate_state(old_m, old_s); validate_manifest(new_m)
    if old_m['course_id'] != new_m['course_id']: raise ValueError('Cannot merge different courses')
    result = initial_state(new_m); old = {i['id']: i for i in old_m['items']}
    result['archived'] = copy.deepcopy(old_s['archived'])
    new_ids = {i['id'] for i in new_m['items']}
    for item in new_m['items']:
        prior = old.get(item['id'])
        if prior:
            if prior['content_sha256'] == item['content_sha256']:
                result['checked'][item['id']] = old_s['checked'][item['id']]
                if item['id'] in old_s['needs_review']: result['needs_review'].append(item['id'])
            else:
                result['needs_review'].append(item['id'])
                result['archived'].append({k: prior[k] for k in ('id','title','content_sha256')} | {'checked': old_s['checked'][item['id']]})
    for identifier, item in old.items():
        if identifier not in new_ids:
            result['archived'].append({k: item[k] for k in ('id','title','content_sha256')} | {'checked': old_s['checked'][identifier]})
    validate_state(new_m, result)
    return result


def parse_xml(raw):
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper(): raise ValueError('DTD/entity declarations forbidden')
    return etree.fromstring(raw, etree.XMLParser(resolve_entities=False, no_network=True))


def read_parts(path):
    path = Path(path)
    if path.suffix.lower() != '.docx' or path.stat().st_size > MAX_DOCX: raise ValueError('Expected a bounded macro-free DOCX')
    with zipfile.ZipFile(path) as z:
        infos = z.infolist(); names = [x.filename for x in infos]
        if len(names) > 20000 or len(names) != len(set(names)) or sum(i.file_size for i in infos) > MAX_EXPANDED:
            raise ValueError('Oversized or duplicate DOCX entries')
        for i in infos:
            p = PurePosixPath(i.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in i.filename or i.flag_bits & 1:
                raise ValueError('Unsafe or encrypted archive entry')
            if 'vbaproject' in i.filename.lower(): raise ValueError('Macros are not supported')
        return {i.filename: z.read(i) for i in infos}


def manifest_xml(m, s):
    validate_state(m, s)
    root = etree.Element('{'+NS['lp']+'}progress', nsmap={'lp': NS['lp']})
    root.text = json.dumps({'manifest': m, 'state': s}, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)


def _payload(parts):
    candidates = []
    for name, raw in parts.items():
        if name.startswith('customXml/') and name.endswith('.xml') and NS['lp'].encode() in raw[:1000]:
            root = parse_xml(raw)
            if root.tag == '{'+NS['lp']+'}progress': candidates.append((name,root))
    if len(candidates) != 1: raise ValueError('Progress inventory missing or duplicated; do not infer unchecked state')
    name, root = candidates[0]
    if len(root.text or '') > LIMIT: raise ValueError('Oversized progress inventory')
    payload = json.loads(root.text or '')
    validate_state(payload['manifest'], payload['state'])
    return name, payload


def _tag(sdt):
    node = sdt.find('w:sdtPr/w:tag', NS)
    return node.get('{'+NS['w']+'}val', '') if node is not None else ''


def inspect_docx(path):
    parts = read_parts(path); name, data = _payload(parts)
    m, saved = data['manifest'], data['state']; current = copy.deepcopy(saved)
    root = parse_xml(parts['word/document.xml']); found = {}
    for sdt in root.findall('.//w:sdt', NS):
        tag = _tag(sdt)
        if not tag.startswith(TRACK): continue
        identifier = tag[len(TRACK):]
        if identifier in found or identifier not in current['checked']: raise ValueError('Duplicate or unknown section checkbox')
        mark = sdt.find('w:sdtPr/w14:checkbox/w14:checked', NS)
        if mark is None: raise ValueError('Checkbox state stripped; do not infer zero')
        raw = mark.get('{'+NS['w14']+'}val')
        if raw not in {'0','1','true','false','on','off'}: raise ValueError('Invalid checkbox state')
        found[identifier] = raw in {'1','true','on'}
    if set(found) != set(current['checked']): raise ValueError('Section checkboxes missing; document is not a complete progress carrier')
    current['checked'] = found
    current['needs_review'] = [i for i in current['needs_review'] if not found[i]]
    report = summary(m, current)
    expected = _summary_values(m, current)
    stale = current != saved
    for sdt in root.findall('.//w:sdt', NS):
        tag = _tag(sdt)
        if tag in expected:
            content=sdt.find('w:sdtContent',NS)
            if content is None:raise ValueError('Progress snapshot content is missing')
            text = ''.join(content.itertext())
            stale |= text != expected[tag]
    return {'manifest': m, 'state': current, 'summary': report, 'snapshot_stale': bool(stale),
            'inventory_part': name, 'source_sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            'warning': 'Self-reported completion only. Inspect live checkbox states, not stale printed counters. No learner workspace was updated.'}


def _count_text(c):
    return f"{c['done']} / {c['total']} sections · {c['percent']:.1f}%" if c['percent'] is not None else 'No countable sections'


def _summary_values(m, s):
    report = summary(m,s)
    out = {SUMMARY+'all': _count_text(report['overall'])}
    out.update({SUMMARY+'unit:'+key(u)[:20]: _count_text(c) for u,c in report['units'].items()})
    out.update({STATUS+i['id']: ('NEEDS REVIEW' if i['id'] in s['needs_review'] else 'DONE' if s['checked'][i['id']] else 'NOT DONE') for i in m['items']})
    return out


def _sdt(paragraph, tag, text, *, checkbox=False, checked=False):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    element = OxmlElement('w:sdt'); props = OxmlElement('w:sdtPr')
    occurrence=len(paragraph._p.getroottree().getroot().findall('.//w:sdt', NS))
    for local, value in [('alias',tag),('tag',tag),('id',str(int(key([tag,occurrence])[:7],16)+1))]:
        n=OxmlElement('w:'+local); n.set(qn('w:val'),value); props.append(n)
    if checkbox:
        cb=etree.SubElement(props,'{'+NS['w14']+'}checkbox')
        for local,value in [('checked','1' if checked else '0'),('checkedState','2611'),('uncheckedState','2610')]:
            n=etree.SubElement(cb,'{'+NS['w14']+'}'+local);n.set('{'+NS['w14']+'}val',value)
            if local!='checked':n.set('{'+NS['w14']+'}font','DejaVu Sans')
        text='☑' if checked else '☐'
    element.append(props); content=OxmlElement('w:sdtContent')
    run=OxmlElement('w:r'); run_props=OxmlElement('w:rPr')
    if checkbox:
        font=OxmlElement('w:rFonts');font.set(qn('w:ascii'),'DejaVu Sans');font.set(qn('w:hAnsi'),'DejaVu Sans');run_props.append(font)
    run.append(run_props); t=OxmlElement('w:t');t.text=text;run.append(t);content.append(run);element.append(content)
    paragraph._p.append(element)
    return element


def attach_manifest(doc, m):
    from docx.opc.part import Part
    from docx.opc.packuri import PackURI
    package=doc.part.package
    part=Part(PackURI('/'+PART),'application/xml',manifest_xml(m,initial_state(m)),package)
    doc.part.relate_to(part,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXml')
    ds='http://schemas.openxmlformats.org/officeDocument/2006/customXml'
    props=etree.Element('{'+ds+'}datastoreItem',nsmap={'ds':ds})
    props.set('{'+ds+'}itemID','{'+str(uuid.uuid5(uuid.NAMESPACE_URL,m['course_id']+VERSION)).upper()+'}')
    refs=etree.SubElement(props,'{'+ds+'}schemaRefs'); ref=etree.SubElement(refs,'{'+ds+'}schemaRef');ref.set('{'+ds+'}uri',NS['lp'])
    property_part=Part(PackURI('/customXml/learningProgressProps.xml'),
        'application/vnd.openxmlformats-officedocument.customXmlProperties+xml',etree.tostring(props),package)
    part.relate_to(property_part,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps')


def add_overview(doc, m):
    from tools.gen_utils import add_callout, add_table_with_header, add_bookmark
    p=doc.add_heading('My section progress',level=2);add_bookmark(p,'learning_progress')
    add_callout(doc,'Tick the box at the end of a section after working through its teaching and attempting its practice. The percentage counts equally weighted main sections, not pages, exercise accuracy, vocabulary mastery or certification.',label='Your completion record',kind='key',auto_math=False)
    p=doc.add_paragraph('Overall snapshot: ');_sdt(p,SUMMARY+'all',_count_text(summary(m,initial_state(m))['overall']))
    doc.add_paragraph('Word saves the checkboxes, but this macro-free guide does not recalculate percentages when clicked. Save it, then run the progress refresh command or ask your AI to inspect the saved checkboxes. The full interactive HTML edition updates percentages instantly; Save my copy preserves them for reopening or upload.')
    table=add_table_with_header(doc,['Unit','Completion snapshot'],[[u['id']+' · '+u['title'],''] for u in m['units']],widths_dxa=[6460,2900],auto_math=False)
    for row,unit in zip(table.rows[1:],m['units']):
        c=summary(m,initial_state(m))['units'][unit['id']]
        _sdt(row.cells[1].paragraphs[0],SUMMARY+'unit:'+key(unit['id'])[:20],_count_text(c))
    doc.add_paragraph('The saved file is a portable self-report, not the authoritative learner workspace. An AI must inspect the actual checkboxes or saved interactive record and recompute totals before reporting progress. Missing controls are unknown—not zero. A tick is never evidence of independent mastery.')


def add_unit(doc,m,unit_id):
    p=doc.add_paragraph('Unit completion snapshot: ')
    _sdt(p,SUMMARY+'unit:'+key(str(unit_id))[:20],_count_text(summary(m,initial_state(m))['units'][str(unit_id)]))


def add_section(doc,m,number):
    from tools.gen_utils import add_bookmark
    item=next(i for i in m['items'] if i['number']==str(number))
    p=doc.add_paragraph();p.paragraph_format.keep_together=True
    add_bookmark(p,'progress_'+item['id'])
    _sdt(p,TRACK+item['id'],'',checkbox=True)
    p.add_run(' '+item['number']+' · I worked through this section (self-reported).').bold=True
    p=doc.add_paragraph('Saved status snapshot: ');_sdt(p,STATUS+item['id'],'NOT DONE')


def write_copy(parts, out):
    out=Path(out)
    if out.suffix.lower()!='.docx' or out.exists(): raise FileExistsError('Choose a new .docx output; originals are never overwritten')
    out.parent.mkdir(parents=True,exist_ok=True)
    fd,temporary=tempfile.mkstemp(prefix='.progress-',suffix='.docx',dir=out.parent);os.close(fd)
    try:
        with zipfile.ZipFile(temporary,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
            for name,data in sorted(parts.items()):
                info=zipfile.ZipInfo(name,(2000,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
                z.writestr(info,data)
        with out.open('xb') as destination, open(temporary,'rb') as source:
            import shutil
            shutil.copyfileobj(source,destination)
    finally:
        Path(temporary).unlink(missing_ok=True)


def refresh_docx(source,out,state=None):
    report=inspect_docx(source);m=report['manifest'];s=report['state'] if state is None else state
    validate_state(m,s)
    parts=read_parts(source);root=parse_xml(parts['word/document.xml']);texts=_summary_values(m,s)
    for sdt in root.findall('.//w:sdt',NS):
        tag=_tag(sdt)
        if tag.startswith(TRACK):
            identifier=tag[len(TRACK):];checked=s['checked'][identifier]
            sdt.find('w:sdtPr/w14:checkbox/w14:checked',NS).set('{'+NS['w14']+'}val','1' if checked else '0')
            for t in sdt.findall('w:sdtContent//w:t',NS):t.text='☑' if checked else '☐'
        elif tag in texts:
            content=sdt.find('w:sdtContent',NS)
            for child in list(content):content.remove(child)
            r=etree.SubElement(content,'{'+NS['w']+'}r');etree.SubElement(r,'{'+NS['w']+'}t').text=texts[tag]
    parts['word/document.xml']=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
    parts[report['inventory_part']]=manifest_xml(m,s)
    write_copy(parts,out)
    return inspect_docx(out)


def protect_existing(path):
    path=Path(path)
    if not path.exists():return
    parts=read_parts(path)
    has_track=TRACK.encode() in parts.get('word/document.xml',b'')
    has_inventory=any(name.startswith('customXml/') and NS['lp'].encode() in value[:1000] for name,value in parts.items())
    if not has_track and not has_inventory:return
    r=inspect_docx(path)
    if any(r['state']['checked'].values()) or r['state']['needs_review'] or r['state']['archived']:
        raise ValueError('Existing guide contains personal progress. Use a new output directory, then migrate progress explicitly; it must not be reset by a rebuild.')


def _inspect_html(path):
    """Inspect a legacy P9 progress-reader .html. The portable study-pack does not ship that reader."""
    try:from tools.guide_progress_reader import inspect_html
    except ModuleNotFoundError as exc:
        if exc.name not in ('tools','tools.guide_progress_reader'):raise
        raise SystemExit(f'{path.name}: inspecting a progress-reader .html needs tools/guide_progress_reader.py '
                         '(the legacy P9 reader), which this copy does not ship. Inspect the Study_Guide.docx '
                         'instead, or run this command from the full Learning Protocol.') from None
    return inspect_html(path)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['inspect','refresh','carry','import'])
    p.add_argument('source',type=Path);p.add_argument('--out',type=Path);p.add_argument('--new-guide',type=Path);p.add_argument('--state',type=Path)
    a=p.parse_args()
    if a.action=='inspect':
        if a.source.suffix.lower()=='.html':result=_inspect_html(a.source)
        else:result=inspect_docx(a.source)
    elif not a.out:p.error('--out must be a new file')
    elif a.action=='refresh':result=refresh_docx(a.source,a.out)
    elif a.action=='carry':
        if not a.new_guide:p.error('--new-guide is required')
        if a.source.suffix.lower()=='.html':old=_inspect_html(a.source)
        else:old=inspect_docx(a.source)
        new=inspect_docx(a.new_guide)
        result=refresh_docx(a.new_guide,a.out,migrate(old['manifest'],old['state'],new['manifest']))
    else:
        if not a.state:p.error('--state is required')
        if a.state.stat().st_size>LIMIT:p.error('Progress record too large')
        record=json.loads(a.state.read_text())
        result=refresh_docx(a.source,a.out,record.get('state',record))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
