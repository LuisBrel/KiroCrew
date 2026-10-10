from docx import Document
from tools.code_presentation import append_code
from tools.gen_utils import add_code_block, FONT_CODE


def test_python_syntax_is_colour_not_rewritten_text_or_execution():
    source="import os\n# No execution\nmessage = 'literal x^2'\nif True:\n    print(message)\n"
    doc=Document();p=doc.add_paragraph();append_code(p,source,language='python')
    assert p.text==source
    assert len({str(r.font.color.rgb) for r in p.runs})>=3
    assert not p._p.xpath('.//m:oMath')
    assert all(r.font.name=='Aptos Mono' for r in p.runs)


def test_invalid_or_partial_code_is_preserved():
    source="value = '''unfinished"
    doc=Document();p=doc.add_paragraph();append_code(p,source,language='python')
    assert p.text==source


def test_generic_outputs_use_the_canonical_monospace_font():
    doc=Document();add_code_block(doc,'4\n[9, 16]\n[]\n')
    assert all(r.font.name==FONT_CODE for r in doc.paragraphs[-1].runs)
