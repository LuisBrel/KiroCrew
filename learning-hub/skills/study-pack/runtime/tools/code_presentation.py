"""Editable syntax colour for explicitly labelled Python; tokenization never executes code."""
from __future__ import annotations
import io
import keyword
import tokenize
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def append_code(paragraph, code: str, *, language=None, font='Aptos Mono'):
    code=str(code); ranges=[]
    if language=='python':
        lines=code.splitlines(keepends=True); starts=[0]
        for line in lines: starts.append(starts[-1]+len(line))
        try:
            for token in tokenize.generate_tokens(io.StringIO(code).readline):
                colour=None
                if token.type==tokenize.NAME and keyword.iskeyword(token.string): colour='8F3F27'
                elif token.type==tokenize.STRING: colour='365D49'
                elif token.type==tokenize.NUMBER: colour='815B10'
                elif token.type==tokenize.COMMENT: colour='6E6258'
                if colour:
                    a=starts[token.start[0]-1]+token.start[1];b=starts[token.end[0]-1]+token.end[1]
                    ranges.append((a,b,colour,token.type==tokenize.COMMENT))
        except (tokenize.TokenError,IndentationError,SyntaxError,IndexError): ranges=[]
    def run(text,colour='221B16',italic=False):
        if not text:return
        r=paragraph.add_run(text);r.font.name=font;r.font.size=Pt(9.5)
        r.font.color.rgb=RGBColor.from_string(colour);r.italic=italic
        props=r._r.get_or_add_rPr();props.append(OxmlElement('w:noProof'));fonts=props.rFonts
        if fonts is None: fonts=OxmlElement('w:rFonts');props.insert(0,fonts)
        for slot in ('ascii','hAnsi','eastAsia','cs'):fonts.set(qn('w:'+slot),font)
    cursor=0
    for a,b,colour,italic in ranges:
        run(code[cursor:a]);run(code[a:b],colour,italic);cursor=b
    run(code[cursor:])
