from docx import Document
from tools.gen_utils import add_rich_text
from tools.math_omml import split_legacy_math


def test_input_output_acronym_remains_prose():
    text='Choose sequential execution, async I/O, threads, or processes.'
    doc=Document();paragraph=doc.add_paragraph();add_rich_text(paragraph,text,auto_math=True)
    assert paragraph.text==text
    assert not paragraph._p.xpath('.//m:f')
    assert not any(flag and 'I/O' in value for flag,value in split_legacy_math(text))


def test_explicit_fraction_and_real_legacy_ratio_are_preserved():
    doc=Document();paragraph=doc.add_paragraph()
    add_rich_text(paragraph,'Explicit $I/O$ and legacy x/y.',auto_math=True)
    assert paragraph._p.xpath('.//m:oMath')
    assert any(flag and 'x/y' in value for flag,value in split_legacy_math('Compute x/y.'))


def test_parenthesized_input_output_is_not_algebra():
    doc=Document();paragraph=doc.add_paragraph()
    add_rich_text(paragraph,'Input/output (I/O) waits are separate from CPU work.',auto_math=True)
    assert '(I/O)' in paragraph.text and not paragraph._p.xpath('.//m:f')


def test_coverage_state_column_has_room_for_implemented():
    from tools.curriculum_coverage import add_overview
    doc=Document()
    package={'coverage_requirements':{'scope':'Fixture','target':'Build a small model','capabilities':[
        {'id':'X','outcome':'Build','status':'implemented','assessment':'Execute a checked test'}]}}
    add_overview(doc,package,{'gaps':[]})
    table=doc.tables[0]
    assert table.columns[1].width.twips>=1600
    assert table.cell(1,1).text=='implemented'
