"""Regression checks for the unified guide and its non-executable visual grammar."""
import io
import json
import zipfile
from pathlib import Path
import pytest
from docx import Document
from tools.archive_sources import archive_members, safe_member_name
from tools.visual_assets import visual_issues, render_visual
from tools.unified_study_guide import _record, build_unified_guide, anchor
from tools.build_docs import BuildContext
from tools.gen_utils import add_steps_table
from tools.unified_quality import audit
import importlib.util as _importlib_util
import pytest as _pytest
NEEDS_MATPLOTLIB = _pytest.mark.skipif(_importlib_util.find_spec('matplotlib') is None,
                                       reason='draws with matplotlib (learning-hub/requirements.txt)')


def zipped(items):
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        for name,content in items:z.writestr(name,content)
    return stream.getvalue()


@pytest.mark.parametrize('name',['../escape.txt','/absolute.txt','C:/escape.txt','a/../../b.txt','a\\..\\..\\b.txt'])
def test_archive_rejects_unsafe_paths(name):
    with pytest.raises(ValueError):safe_member_name(name)


def test_nested_archive_excludes_generated_outputs():
    data=zipped([('sources.zip',zipped([('lesson.txt','original'),('study_pack/Study_Guide.docx','old')])),('study_outputs/answer.txt','old')])
    assert list(archive_members(data))==[('sources.zip!/lesson.txt',b'original')]


def test_archive_rejects_casefold_collisions():
    with pytest.raises(ValueError):list(archive_members(zipped([('A.txt','one'),('a.txt','two')])))


def test_visual_contract_rejects_nonfinite_data():
    spec={'id':'v','kind':'plot','title':'Plot','purpose':'Compare','caption':'Synthetic','alt_text':'A curve','x_label':'x','y_label':'y','series':[{'x':[0,1],'y':[0,float('nan')]}]}
    assert any('finite' in x for x in visual_issues(spec))


@NEEDS_MATPLOTLIB
def test_matrix_assets_include_editable_specification(tmp_path):
    spec={'id':'matrix','kind':'matrix','title':'Array','purpose':'Read positions','caption':'Synthetic','alt_text':'Two rows and columns','panels':[{'values':[[1,2],[3,4]]}]}
    result=render_visual(spec,tmp_path)
    assert all((tmp_path/result[key]).is_file() for key in ('png','svg','specification'))


def test_question_bank_rejects_missing_answers_and_duplicate_ids():
    bank=[]
    with pytest.raises(ValueError):_record(bank,'Question','',identifier='Q1')
    _record(bank,'Question','Answer',identifier='Q1')
    with pytest.raises(ValueError):_record(bank,'Other','Answer',identifier='Q1')


def test_worked_step_prose_is_not_an_equation():
    doc=Document();table=add_steps_table(doc,[{'work':'The gradient points across the intensity boundary.','reason':'Interpret the direction.'}])
    cell=table.cell(1,1)
    assert 'The gradient points across' in cell.text
    assert not cell._tc.xpath('.//m:oMath')


@pytest.mark.parametrize("example_title", ["Find the total", "Find the total $E[X^2]$"])
def test_unified_guide_is_self_contained_and_not_auto_approved(tmp_path, example_title):
    package={'meta':{'course_name':'Test','course_code':'T1','course_type':'hybrid','language':'en','assessment_type':'practice','generated_from':['source.md'],'source_policy':'Retained source'},'how_to_use':'Attempt before answers.','glossary':[{'term':'Value','definition':'A quantity.'}],'units':[{'number':'1','title':'Beginning','objectives':['Add values'],'sections':[{'number':'1.1','title':'Addition','summary':'Combine two values.','worked_examples':[{'title':example_title,'question':'Add 2 and 3.','answer':'5','steps':[{'work':'2+3=5','reason':'Add the two values.'}]}],'practice_problems':[{'problem':'Add 3 and 4.','answer':'7','hint':'Count forward.'}],'recall_questions':[{'question':'What does addition do?','answer':'It combines values.'}]}]}],'assessment':{'overview':'Authored practice','task_types':['calculate']}}
    before=json.dumps(package,sort_keys=True)
    course=tmp_path/'course';course.mkdir()
    ctx=BuildContext(package,[tmp_path,course])
    doc=build_unified_guide(package,ctx)
    assert json.dumps(package,sort_keys=True)==before
    names=[x.get('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}name') for x in doc.element.xpath('.//w:bookmarkStart')]
    assert names.index('glossary')<names.index('unit_1')
    assert anchor('a:P-1.1-1') in names
    assert any('Find the total' in p.text for p in doc.paragraphs)
    question_paragraphs=[p for p in doc.paragraphs if p._p.xpath('.//w:hyperlink') and p._p.xpath('.//w:bookmarkStart')]
    assert question_paragraphs
    assert all(p.paragraph_format.keep_together for p in question_paragraphs)
    docx=course/'Study_Guide.docx';doc.save(docx)
    contract=course/'assets'/'study_package.json';contract.write_text(json.dumps(package))
    report=audit(docx,contract)
    assert report['structural_status']=='pass',report['errors']
    assert report['publication_status']=='draft'
    assert report['visual_review_status']=='pending'


def test_probability_bars_do_not_pair_across_parenthesized_groups():
    from tools.math_omml import LatexParser
    from lxml import etree
    nodes=LatexParser(r'P(A|B)=P(B|A)P(A)/P(B)').parse()
    serialized=''.join(etree.tostring(n).decode() for n in nodes)
    assert serialized.count('m:begChr m:val="("')==4
    assert 'm:begChr m:val="|"' not in serialized
    text=''.join(''.join(n.itertext()) for n in nodes)
    assert 'A|B' in text and 'B|A' in text


def test_latex_text_inside_working_stays_in_native_math():
    doc=Document()
    table=add_steps_table(doc,[{'work':r'\text{want }P(A\mid B);\ \text{given forward rates}', 'reason':'Choose the target probability.'}])
    assert table.cell(1,1)._tc.xpath('.//m:oMath')
    assert r'\text' not in table.cell(1,1).text
