"""Native list alignment is consistent between styles and numbering definitions."""
from docx import Document
from docx.oxml.ns import qn
from tools.gen_utils import _configure_lists


def test_native_numbering_tabs_match_text_indent():
    doc=Document();_configure_lists(doc)
    root=doc.part.numbering_part.element
    for name in ('List Bullet','List Number'):
        style=doc.styles[name]
        ppr=style.element.get_or_add_pPr()
        assert ppr.find(qn('w:contextualSpacing')) is None
        identifier=ppr.find('.//'+qn('w:numId')).get(qn('w:val'))
        number=root.find(qn('w:num')+'[@'+qn('w:numId')+"='"+identifier+"']")
        aid=number.find(qn('w:abstractNumId')).get(qn('w:val'))
        abstract=root.find(qn('w:abstractNum')+'[@'+qn('w:abstractNumId')+"='"+aid+"']")
        level=abstract.find(qn('w:lvl'))
        tab=level.find('.//'+qn('w:tab'))
        assert tab.get(qn('w:val'))=='num'
        assert int(tab.get(qn('w:pos')))==style.paragraph_format.left_indent.twips
        assert level.find(qn('w:suff')).get(qn('w:val'))=='tab'


def test_list_configuration_is_idempotent_and_does_not_change_teaching_text():
    doc=Document();paragraph=doc.add_paragraph('Quoted source wording stays unchanged.',style='List Bullet')
    _configure_lists(doc);before=doc.part.numbering_part.element.xml
    _configure_lists(doc)
    assert doc.part.numbering_part.element.xml==before
    assert paragraph.text=='Quoted source wording stays unchanged.'
