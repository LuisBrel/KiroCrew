"""Source-preserving reading blocks and restrained, editable Word annotations.

Reading views are presentation metadata, not replacement source text. Explicit
views must reconstruct the complete original field (whitespace aside). Automatic
views only split at safe sentence boundaries and emphasize existing defined terms.
"""
from __future__ import annotations
import hashlib
import re
from typing import Iterable
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

VERSION = 'annotated-reading-v2'
ROLES = {
    'term': ('8F3F27', None, True),
    'key': ('352419', 'FFF0C2', True),
    'contrast': ('244D40', 'E7F0E9', True),
    'caution': ('862E25', 'FBE9E4', True),
}
from tools.reading_layout import (
    PROTECTED, ABBREVIATIONS, reading_segments, is_question,
    language_reading, guidance_mode, guidance_values, condition_action,
    sentence_spans, route_activities,
)

LEGACY_PROTECTED = re.compile(r'(\*\*[^*]+\*\*|```[\s\S]*?```|`[^`\n]*`|\$\$[\s\S]*?\$\$|\$(?:\\.|[^$\n])+\$)')
LEGACY_ABBREVIATIONS = re.compile(r'(?:\b(?:e\.g|i\.e|etc|Dr|Mr|Mrs|Prof|Fig|Eq|vs|z\.B|bzw|ca)\.|\b[A-Z]\.)$', re.I)


def normalize(text: str) -> str:
    return ' '.join(str(text).split())


def chunks(text: str, max_chars: int = 480, protected_extra=()) -> list[str]:
    """Contiguous source spans; never truncate or split protected mathematics/code."""
    text = str(text).strip()
    if not text: return []
    protected = [(m.start(), m.end()) for m in LEGACY_PROTECTED.finditer(text)] + list(protected_extra)
    boundaries=[]
    for match in re.finditer(r'(?<=[.!?])\s+(?=[A-ZÄÖÜ0-9“"(])|\n\s*\n',text):
        if any(a <= match.start() < b for a,b in protected): continue
        if LEGACY_ABBREVIATIONS.search(text[max(0,match.start()-12):match.start()]): continue
        boundaries.append((match.start(),match.end()))
    result=[]; start=0; previous=None
    for end,next_start in boundaries+[(len(text),len(text))]:
        if end-start>max_chars and previous and previous[0]>start:
            result.append(text[start:previous[0]].strip());start=previous[1]
        previous=(end,next_start)
    if text[start:].strip(): result.append(text[start:].strip())
    assert normalize(' '.join(result))==normalize(text)
    return result


def _terms(section: dict) -> list[str]:
    """Use authored terminology, not words guessed to be important by their length."""
    terms = section.get('emphasis_terms', [])
    terms = [terms] if isinstance(terms, str) else list(terms or [])
    if section.get('cando') or section.get('can_do') or section.get('teaching_mode') == 'language':
        terms += ['finite verb','main clause','subordinate clause','word order','case','gender','accusative','dative','nominative','pronunciation','stress','register','Perfekt','Präteritum']
    for item in section.get('definitions', []) or []:
        term = item.get('term', '') if isinstance(item, dict) else (item[0] if isinstance(item, (list,tuple)) and item else '')
        if isinstance(term, str) and 3 <= len(term) <= 65:
            terms.append(term)
    unique = {}
    for term in terms:
        if isinstance(term, str) and 3 <= len(term.strip()) <= 65:
            unique.setdefault(term.strip().casefold(), term.strip())
    return list(unique.values())[:80]


def _matches(text: str, quote: str) -> Iterable[re.Match]:
    return re.finditer(r'(?<!\w)' + re.escape(quote) + r'(?!\w)', text, re.I)


def spans(text: str, emphasis: list[dict] | None = None, *, strict=True) -> list[tuple[int,int,str]]:
    result = []
    protected = [(m.start(),m.end()) for m in PROTECTED.finditer(text)]
    if emphasis is not None and not isinstance(emphasis,list):
        if strict: raise ValueError('Annotations must be a list')
        return []
    for spec in emphasis or []:
        if not isinstance(spec,dict):
            if strict: raise ValueError('Annotation must be an object')
            continue
        quote, role = spec.get('text',''), spec.get('role','term')
        if not isinstance(quote,str) or not quote.strip() or len(quote)>140 or not isinstance(role,str) or role not in ROLES:
            if strict: raise ValueError('Invalid annotation text or semantic role')
            continue
        candidates = list(_matches(text,quote))
        occurrence = spec.get('occurrence',1)
        if not isinstance(occurrence,int) or isinstance(occurrence,bool) or not 1<=occurrence<=len(candidates):
            if strict: raise ValueError('Annotation quote/occurrence not found: '+quote)
            continue
        match=candidates[occurrence-1]; a,b=match.span()
        if any(a<y and x<b for x,y in protected+[(x,y) for x,y,_ in result]):
            if strict: raise ValueError('Annotation overlaps another mark, code, or mathematics: '+quote)
            continue
        if len(result)>=4 or sum(y-x for x,y,_ in result)+(b-a)>max(45,len(text)*.34):
            if strict: raise ValueError('Annotation budget exceeded; mark phrases, not paragraphs')
            continue
        result.append((a,b,role))
    return sorted(result)


def automatic_emphasis(text: str, section: dict) -> list[dict]:
    """Select exact authored terms without labelling the first one a governing rule.

    An occurrence inside existing bold, code or mathematics is skipped; a later
    eligible occurrence can still be marked. No domain fact or comparison is
    invented. Authored semantic roles remain authoritative when supplied.
    """
    result=[]
    for term in sorted(_terms(section), key=len, reverse=True):
        for occurrence, _ in enumerate(_matches(text, term), 1):
            candidate=result+[{'text':term,'role':'term','occurrence':occurrence}]
            if len(spans(text,candidate,strict=False))==len(candidate):
                result=candidate
                break
        if len(result)==3:
            break
    return result


def reading_blocks(section: dict, field: str) -> list[dict]:
    """Retain the v1 source-block indices used by placed illustrations.

    Finer question/idea paragraphs are a render-time projection. Changing these
    indices would silently move existing ``placement.after_block`` illustrations.
    """
    source=str(section.get(field,'') or '')
    views=section.get('reading_views',{})
    if not isinstance(views,dict):
        raise ValueError('reading_views must be an object')
    explicit=views.get(field)
    if explicit is not None:
        if not isinstance(explicit,list) or not explicit:
            raise ValueError('Reading view must contain blocks: '+field)
        for block in explicit:
            if not isinstance(block,dict) or not isinstance(block.get('text'),str) or not block['text'].strip():
                raise ValueError('Empty or invalid reading block')
            if len(str(block.get('title','')))>110:
                raise ValueError('Reading title too long')
            note=block.get('note')
            if note and (not isinstance(note,dict) or not note.get('text') or not note.get('label') or len(str(note.get('text','')))>450):
                raise ValueError('Annotations need a visible label and text')
            emphasis=block.get('emphasis',[])
            if not isinstance(emphasis,list) or any(not isinstance(mark,dict) for mark in emphasis):
                raise ValueError('Reading emphasis must be a list of annotation objects')
            spans(block['text'],emphasis)
        if normalize(' '.join(b['text'] for b in explicit))!=normalize(source):
            raise ValueError('Reading view drops, adds, or changes source text: '+field)
        return explicit
    result=[]
    for paragraph in re.split(r'\n\s*\n',source):
        for part in chunks(paragraph):
            result.append({'text':part,'emphasis':automatic_emphasis(part,section)})
    return result


def view_issues(section: dict) -> list[str]:
    errors=[]
    views=section.get('reading_views',{})
    if not isinstance(views,dict): return ['reading_views must be an object']
    for field in views:
        if field not in {'summary','explanation','deep_dive'}:
            errors.append('Unsupported reading-view source field: '+field); continue
        try: reading_blocks(section,field)
        except (ValueError,TypeError,AttributeError) as exc: errors.append(str(exc))
    return errors


def annotated_run(paragraph, text: str, emphasis=None, *, auto_math=False, size=None, selected=None):
    from tools.gen_utils import add_rich_text
    ranges=spans(text,emphasis) if selected is None else selected
    cursor=0
    for a,b,role in ranges:
        add_rich_text(paragraph,text[cursor:a],auto_math=auto_math,size=size)
        color,fill,bold=ROLES[role]
        run=paragraph.add_run(text[a:b]); run.bold=bold
        run.font.color.rgb=RGBColor.from_string(color)
        if size: run.font.size=Pt(size)
        if fill:
            shade=OxmlElement('w:shd'); shade.set(qn('w:val'),'clear'); shade.set(qn('w:fill'),fill)
            run._r.get_or_add_rPr().append(shade)
        cursor=b
    add_rich_text(paragraph,text[cursor:],auto_math=auto_math,size=size)


def render_note(doc,note:dict):
    from tools.gen_utils import add_rich_text
    p=doc.add_paragraph(); pf=p.paragraph_format
    pf.left_indent=Inches(.16); pf.right_indent=Inches(.08)
    pf.space_before=Pt(2); pf.space_after=Pt(9); pf.keep_together=True
    r=p.add_run(note['label']+'  '); r.bold=True; r.font.size=Pt(9)
    r.font.color.rgb=RGBColor.from_string('8F3F27')
    add_rich_text(p,note['text'],size=9.5,auto_math=False)
    borders=OxmlElement('w:pBdr'); side=OxmlElement('w:left')
    for k,v in {'val':'single','sz':'10','space':'7','color':'B07A1D'}.items(): side.set(qn('w:'+k),v)
    borders.append(side); p._p.get_or_add_pPr().append(borders)
    return p


def _reading_context(section: dict, parent: dict | None = None) -> dict:
    """Inherit vocabulary for a studio, never its parent's prose or reading view."""
    context=dict(section)
    if parent:
        context['emphasis_terms']=_terms(section)+_terms(parent)
    return context


def reading_plan(section: dict, field: str, *, parent: dict | None = None,
                 course_type: str | None = None) -> list[dict]:
    """Shared plan for rendering and truthful per-surface readability metrics."""
    context=_reading_context(section,parent)
    continuous=language_reading(section,parent,course_type)
    if continuous:
        context['teaching_mode']='language'
    explicit=field in section.get('reading_views',{})
    planned=[]
    for block in reading_blocks(section,field):
        authored=spans(block['text'],block.get('emphasis',[])) if explicit else []
        pieces=reading_segments(block['text'], protected_extra=[(a,b) for a,b,_ in authored],
                               continuous=continuous)
        segments=[]
        cursor=0
        for piece in pieces:
            offset=block['text'].find(piece,cursor)
            if offset<0:
                raise ValueError('Reading split lost its source position')
            cursor=offset+len(piece)
            selected=[(a-offset,b-offset,role) for a,b,role in authored if offset<=a and b<=cursor]
            # An empty legacy view does not suppress all concept cues. A nonempty
            # authored selection is not expanded or reinterpreted automatically.
            if not authored:
                selected=spans(piece,automatic_emphasis(piece,context))
            segments.append({'text':piece,'selected':selected,
                             'question':not continuous and is_question(piece)})
        if sum(len(s['selected']) for s in segments) < len(authored):
            raise ValueError('Reading split lost an authored annotation')
        planned.append({'block':block,'segments':segments})
    return planned


def reading_metrics(section: dict, field: str, *, parent: dict | None = None,
                    course_type: str | None = None) -> dict:
    plan=reading_plan(section,field,parent=parent,course_type=course_type)
    pieces=[segment for item in plan for segment in item['segments']]
    source=str(section.get(field,'') or '')
    preserved=normalize(' '.join(s['text'] for s in pieces))==normalize(source)
    if not preserved:
        raise ValueError('Reading metrics detected incomplete source text')
    return {'field':field,'blocks':len(plan),'paragraphs':len(pieces),
            'questions':sum(s['question'] for s in pieces),
            'annotations':sum(len(s['selected']) for s in pieces),
            'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
            'source_preserved':preserved,'curated_view':field in section.get('reading_views',{}),
            'long_indivisible_paragraphs':sum(len(s['text'])>700 for s in pieces)}


def render_reading(doc,section:dict,field:str,*,auto_math=False,on_block=None,
                   parent:dict|None=None,course_type:str|None=None):
    plan=reading_plan(section,field,parent=parent,course_type=course_type)
    result=[]
    for block_index,item in enumerate(plan):
        block=item['block']
        if block.get('title'):
            h=doc.add_paragraph(style='Heading 4');h.paragraph_format.keep_with_next=True
            h.add_run(block['title'])
        for index,segment in enumerate(item['segments']):
            p=doc.add_paragraph();pf=p.paragraph_format
            pf.space_after=Pt(7);pf.line_spacing=1.18;pf.widow_control=True
            annotated_run(p,segment['text'],auto_math=auto_math,selected=segment['selected'])
            if segment['question']:
                for run in p.runs:
                    run.bold=True
                # Bind a question to a following explanation, but do not chain
                # a whole question bank into one unbreakable page-sized block.
                following=item['segments'][index+1:index+2]
                pf.keep_with_next=bool(following and not following[0]['question'])
                pf.keep_together=len(segment['text'])<=300
        if block.get('note'):
            render_note(doc,block['note'])
        if on_block:
            on_block(block_index,block)
        result.append({'field':field,'characters':len(block['text']),
                       'paragraphs':len(item['segments']),
                       'annotations':sum(len(s['selected']) for s in item['segments']),
                       'source_sha256':hashlib.sha256(block['text'].encode()).hexdigest()})
    return result



def render_unit_route(doc,unit:dict,*,add_link,section_anchor,label='Unit learning route',language='en'):
    """Complete navigation and actual activity labels, never a copied lesson.

    Link callbacks retain the owning renderer's stable bookmark convention.
    No source summary is shortened, rewritten, or dropped from its lesson.
    """
    sections=unit.get('sections',[])
    if not sections:
        return
    doc.add_heading(label,level=2)
    intro=('Wähle unten eine Lektion. Die Hinweise zeigen, welche Übungen dort verfügbar sind.'
           if language=='de' else
           'Choose a lesson below. The activity labels show what is available in each lesson.')
    p=doc.add_paragraph(intro);p.paragraph_format.space_after=Pt(8)
    for section in sections:
        title=str(section.get('number',''))+' · '+str(section.get('title',''))
        p=doc.add_paragraph()
        add_link(p,title,section_anchor(str(section.get('number',''))))
        activities=route_activities(section,german=language=='de')
        if activities:
            p.add_run().add_break()
            run=p.add_run(' · '.join(activities));run.italic=True;run.font.size=Pt(9.5)
            run.font.color.rgb=RGBColor.from_string('6E6258')
        pf=p.paragraph_format;pf.space_after=Pt(7);pf.line_spacing=1.15
        pf.keep_together=len(title)+sum(map(len,activities))<600
        pf.keep_with_next=False;pf.widow_control=True


def render_guidance(doc,section:dict,ctx):
    """Render choices and limitations as readable source-preserving guidance.

    A formula in a conceptual lesson does not make every limitation a calculation
    prerequisite. Existing conditional instructions show their condition/action
    separately; missing explanations are never manufactured by this renderer.
    """
    kind=guidance_mode(section,ctx.meta.get('course_type'))
    german=ctx.meta.get('language')=='de'
    titles={
        'concept':('How to choose an approach','Conditions and limits'),
        'procedure':('Choose a method','Before solving'),
        'programming':('Implementation choices','Before implementing'),
        'language':('Choose the expression','Before you respond'),
    }
    de_titles={
        'concept':('Einen Ansatz wählen','Bedingungen und Grenzen'),
        'procedure':('Eine Methode wählen','Vor dem Lösen'),
        'programming':('Implementierung auswählen','Vor der Implementierung'),
        'language':('Den passenden Ausdruck wählen','Vor der Antwort'),
    }
    headings=(de_titles if german else titles)[kind]
    for field,title in zip(('method_selection','considerations'),headings):
        values=guidance_values(section.get(field))
        if not values:
            continue
        doc.add_heading(title,level=3)
        for value in values:
            # Independent limitations are not packed into a single Check first
            # box. Language expressions remain intact rather than sentence-mined.
            pieces=([value] if kind=='language' or field=='method_selection'
                    else [value[a:b] for a,b in sentence_spans(value)])
            for piece in pieces:
                pair=condition_action(piece) if field=='method_selection' and kind!='language' else None
                if pair:
                    parts=[('Bedingung' if german else 'Condition',pair[0]),
                           ('Vorgehen' if german else 'Action',pair[1])]
                else:
                    parts=[('',part) for part in reading_segments(piece,continuous=kind=='language')]
                for index,(label,part) in enumerate(parts):
                    p=doc.add_paragraph();pf=p.paragraph_format
                    pf.space_after=Pt(6);pf.line_spacing=1.18;pf.widow_control=True
                    if label:
                        run=p.add_run(label+': ');run.bold=True
                        run.font.color.rgb=RGBColor.from_string('8F3F27')
                    annotated_run(p,part,automatic_emphasis(part,section),auto_math=ctx.auto_math and kind not in {'language','programming'})
                    if pair and index==0:
                        pf.keep_with_next=True
                    pf.keep_together=len(part)<=300


def add_reading_legend(doc):
    p=doc.add_paragraph()
    p.add_run('How the visual cues work  ').bold=True
    text='Key idea · Compare · Caution · Important term'
    annotated_run(p,text,[{'text':'Key idea','role':'key'},{'text':'Compare','role':'contrast'},
                         {'text':'Caution','role':'caution'},{'text':'Important term','role':'term'}])
    p=doc.add_paragraph('Colour is a cue, not a score. Read the conditions, try the task, then use the answer key. Side notes are labelled teaching commentary, not new source evidence.')
    p.paragraph_format.space_after=Pt(10)
