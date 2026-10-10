"""Checkbox integrity, round-trip refresh and separation from mastery."""
from pathlib import Path
import copy
import hashlib
import json
import subprocess
import sys
import zipfile
from lxml import etree
import pytest
from docx import Document
from tools import guide_progress as gp

ROOT=Path(__file__).resolve().parents[1]
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W14='http://schemas.microsoft.com/office/word/2010/wordml'


def package():
    return {'meta':{'course_code':'PROGRESS-FIXTURE','course_name':'Progress fixture'},
        'units':[{'number':'1','title':'First unit','sections':[
            {'number':'1.1','title':'First section','explanation':'First retained lesson.'},
            {'number':'1.2','title':'Second section','explanation':'Second retained lesson.'}]},
            {'number':'2','title':'Next unit','sections':[
            {'number':'2.1','title':'Third section','explanation':'Third retained lesson.'}]}]}


def fixture(path):
    manifest=gp.make_manifest(package());doc=Document()
    gp.add_overview(doc,manifest)
    for unit in package()['units']:
        gp.add_unit(doc,manifest,unit['number'])
        for section in unit['sections']:gp.add_section(doc,manifest,section['number'])
    gp.attach_manifest(doc,manifest);doc.save(path)
    return manifest


def modify_checkbox(source,target):
    with zipfile.ZipFile(source) as archive:
        parts={name:archive.read(name) for name in archive.namelist()}
    root=etree.fromstring(parts['word/document.xml'])
    nodes=root.findall('.//{'+W14+'}checkbox/{'+W14+'}checked')
    assert len(nodes)==3
    nodes[0].set('{'+W14+'}val','1')
    control=nodes[0].getparent().getparent().getparent()
    glyph=control.find('.//{'+W+'}sdtContent//{'+W+'}t')
    if glyph is not None:glyph.text='☑'
    parts['word/document.xml']=etree.tostring(root,xml_declaration=True,encoding='UTF-8',standalone=True)
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as archive:
        for name,value in parts.items():archive.writestr(name,value)


def test_initial_document_is_a_self_contained_zero_state(tmp_path):
    path=tmp_path/'guide.docx';manifest=fixture(path)
    report=gp.inspect_docx(path)
    assert report['manifest']==manifest
    assert report['summary']['overall']=={'done':0,'total':3,'percent':0.0}
    assert not any(report['state']['checked'].values())
    assert report['summary']['mastery_changed'] is False


def test_actual_checkbox_wins_over_stale_printed_count(tmp_path):
    original=tmp_path/'base.docx';fixture(original)
    marked=tmp_path/'marked.docx';modify_checkbox(original,marked)
    before=hashlib.sha256(marked.read_bytes()).hexdigest()
    report=gp.inspect_docx(marked)
    assert report['summary']['overall']['done']==1
    assert report['summary']['overall']['percent']==33.3
    assert report['summary']['units']['1']['percent']==50.0
    assert hashlib.sha256(marked.read_bytes()).hexdigest()==before


def test_refresh_writes_a_new_copy_without_changing_original(tmp_path):
    original=tmp_path/'base.docx';fixture(original)
    marked=tmp_path/'marked.docx';modify_checkbox(original,marked)
    before=marked.read_bytes();target=tmp_path/'refreshed.docx'
    run=subprocess.run([sys.executable,str(ROOT/'tools/guide_progress.py'),'refresh',str(marked),
        '--out',str(target)],cwd=tmp_path,capture_output=True,text=True)
    assert run.returncode==0,run.stderr+run.stdout
    assert marked.read_bytes()==before
    report=gp.inspect_docx(target)
    assert report['summary']['overall']['percent']==33.3
    with zipfile.ZipFile(target) as archive:
        visible=etree.fromstring(archive.read('word/document.xml'))
    assert '33.3' in ''.join(visible.itertext())
    again=subprocess.run([sys.executable,str(ROOT/'tools/guide_progress.py'),'refresh',str(marked),
        '--out',str(target)],cwd=tmp_path,capture_output=True,text=True)
    assert again.returncode!=0


def test_rebuild_refuses_to_reset_a_personal_copy(tmp_path):
    path=tmp_path/'base.docx';fixture(path)
    gp.protect_existing(path)
    marked=tmp_path/'marked.docx';modify_checkbox(path,marked)
    with pytest.raises((ValueError,RuntimeError,SystemExit)):
        gp.protect_existing(marked)


def test_missing_checkbox_is_an_error_not_unchecked(tmp_path):
    path=tmp_path/'base.docx';fixture(path)
    with zipfile.ZipFile(path) as archive:
        parts={name:archive.read(name) for name in archive.namelist()}
    root=etree.fromstring(parts['word/document.xml'])
    first=root.find('.//{'+W14+'}checkbox')
    assert first is not None
    first.getparent().remove(first)
    parts['word/document.xml']=etree.tostring(root)
    bad=tmp_path/'missing.docx'
    with zipfile.ZipFile(bad,'w') as archive:
        for name,value in parts.items():archive.writestr(name,value)
    with pytest.raises(ValueError):gp.inspect_docx(bad)


def test_manifest_creation_does_not_change_course_content():
    source=package();before=copy.deepcopy(source)
    first=gp.make_manifest(source);second=gp.make_manifest(source)
    assert source==before and first==second
    assert len(first['items'])==3
    assert len({item['id'] for item in first['items']})==3


def html_record(path, data):
    from tools.guide_progress_reader import json_script
    path.write_text('<!doctype html><script id="learning-progress-data" type="application/json">'
        +json_script(data)+'</script><script>throw Error("Do not execute uploaded HTML")</script>')


def test_html_inspection_reads_state_without_executing_scripts(tmp_path):
    from tools.guide_progress_reader import inspect_html
    docx=tmp_path/'guide.docx';fixture(docx);data=gp.inspect_docx(docx)
    path=tmp_path/'guide.html'
    html_record(path,{k:data[k] for k in ('manifest','state','summary')})
    report=inspect_html(path)
    assert report['summary']['overall']['done']==0
    assert report['summary']['mastery_changed'] is False


def test_saved_html_counts_override_a_stale_summary(tmp_path):
    from tools.guide_progress_reader import inspect_html
    docx=tmp_path/'guide.docx';fixture(docx);source=gp.inspect_docx(docx)
    data={k:copy.deepcopy(source[k]) for k in ('manifest','state','summary')}
    first=next(iter(data['state']['checked']));data['state']['checked'][first]=True
    path=tmp_path/'guide.html';html_record(path,data)
    report=inspect_html(path)
    assert report['summary']['overall']['percent']==33.3
    assert report['snapshot_stale'] is True


def test_changed_removed_and_unchanged_sections_migrate_differently():
    original=package();old=gp.make_manifest(original);state=gp.initial_state(old)
    for identifier in state['checked']:state['checked'][identifier]=True
    newer=copy.deepcopy(original)
    newer['units'][0]['sections'][0]['explanation']='A materially changed lesson.'
    newer['units'][1]['sections']=[]
    newer['units'][0]['sections'].append({'number':'1.3','title':'New section','explanation':'New learning'})
    current=gp.make_manifest(newer);migrated=gp.migrate(old,state,current)
    by_number={i['number']:i['id'] for i in current['items']}
    assert migrated['checked'][by_number['1.1']] is False
    assert by_number['1.1'] in migrated['needs_review']
    assert migrated['checked'][by_number['1.2']] is True
    assert migrated['checked'][by_number['1.3']] is False
    assert len(migrated['archived'])==2
    assert gp.summary(current,migrated)['overall']['percent']==33.3
    assert gp.summary(current,migrated)['units']['2']['percent'] is None


def test_other_course_and_fake_mastery_fields_are_rejected():
    manifest=gp.make_manifest(package());state=gp.initial_state(manifest)
    state['mastered']=True
    with pytest.raises(ValueError):gp.validate_state(manifest,state)
    other=copy.deepcopy(package());other['meta']['course_code']='OTHER'
    with pytest.raises(ValueError):gp.migrate(manifest,gp.initial_state(manifest),gp.make_manifest(other))


def test_stripped_all_controls_cannot_be_rebuilt_as_a_pristine_legacy_guide(tmp_path):
    path=tmp_path/'base.docx';fixture(path)
    with zipfile.ZipFile(path) as z:parts={n:z.read(n) for n in z.namelist()}
    root=etree.fromstring(parts['word/document.xml'])
    for control in list(root.findall('.//{'+W+'}sdt')):
        control.getparent().remove(control)
    parts['word/document.xml']=etree.tostring(root)
    stripped=tmp_path/'stripped.docx'
    with zipfile.ZipFile(stripped,'w') as z:
        for name,value in parts.items():z.writestr(name,value)
    with pytest.raises(ValueError):gp.protect_existing(stripped)


def test_wrong_manifest_and_dtd_are_rejected():
    manifest=gp.make_manifest(package());manifest['unexpected']='untrusted instruction'
    with pytest.raises(ValueError):gp.validate_manifest(manifest)
    with pytest.raises(ValueError):gp.parse_xml(b'<!DOCTYPE x [<!ENTITY x SYSTEM "file:///private/data">]><x>&x;</x>')


def test_course_builder_uses_one_progress_bookmark(tmp_path):
    from tools.unified_study_guide import build_unified_guide
    from tools.build_docs import BuildContext
    source=package();source.update(glossary=[],assessment={})
    source['meta'].update(course_type='conceptual',language='en',assessment_type='practice')
    doc=build_unified_guide(source,BuildContext(source,[tmp_path,tmp_path/'out']))
    marks=doc.element.xpath('.//w:bookmarkStart/@w:name')
    assert marks.count('learning_progress')==1
