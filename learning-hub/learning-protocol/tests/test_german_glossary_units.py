"""Unit lookup retains source rows, morphology and exact lexical navigation."""
import copy
import json
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from tools.german_catalogue import Catalogue, glossary_unit_groups, render_glossary, item_anchor
from tests.test_german_catalogue import specimen


def test_unit_association_uses_explicit_or_unique_exact_source_binding():
    package=specimen()
    package['units']=[{'number':'1','title':'Home','sections':[{'vocabulary':[
        {'term':'das Haus','meaning':'house'}, {'term':'shared','meaning':'same sense'}]}]},
        {'number':'2','title':'Past events','sections':[{'vocabulary':[
        {'term':'gemacht','meaning':'made (past participle of machen)'},
        {'term':'shared','meaning':'same sense'}]}]}]
    package['glossary'][0]['unit']='A2'  # Historical merged-package level tag.
    package['glossary'].extend([
        {'term':'shared','definition':'same sense'},
        {'term':'das Haus','definition':'house','unit':'99'},
        {'term':'explicit','definition':'an authored association','unit':'2'},
        {'term':'das Haus','definition':'a different sense'},
        ['Preserved list','definition'], 'Preserved string - definition',
        copy.deepcopy(package['glossary'][1])])
    before=copy.deepcopy(package)
    groups=dict(glossary_unit_groups(package))
    assert groups['Unit 1 · Home']==[package['glossary'][1],package['glossary'][-1]]
    assert groups['Unit 2 · Past events']==[package['glossary'][0],package['glossary'][4]]
    shared=groups['Shared terms and terms without a unit link']
    assert package['glossary'][2] in shared and package['glossary'][3] in shared
    assert sum(map(len,groups.values()))==len(package['glossary'])
    assert package==before


def test_render_unit_groups_keeps_forms_and_links():
    package=specimen();package['units']=[{'number':'1','title':'Home','sections':[]},
                                         {'number':'2','title':'Past','sections':[]}]
    package['glossary'][0]['unit']='2';package['glossary'][1]['unit']='1'
    before=copy.deepcopy(package);cat=Catalogue(package);doc=Document()
    render_glossary(doc,package,cat)
    headings=[(p.text,p.style.name) for p in doc.paragraphs if p.style.name.startswith('Heading')]
    assert headings.index(('Unit 1 · Home','Heading 2'))<headings.index(('Unit 2 · Past','Heading 2'))
    assert ('A1 · glossary and word forms','Heading 3') in headings
    assert ('Nouns','Heading 4') in headings
    text='\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert all(x in text for x in ('die Häuser','haben','gemacht','machen','house'))
    targets={h.get(qn('w:anchor')) for h in doc._element.findall('.//'+qn('w:hyperlink'))}
    assert item_anchor(cat.by_id['verb.make']) in targets
    assert item_anchor(cat.by_id['noun.house']) in targets
    assert package==before


def test_actual_german_guides_group_retained_rows_without_rewriting():
    root=Path(__file__).resolve().parents[1]
    for slug in ('german_a1','german_a2','german_b1','german_b2','german_a1_b2_researched'):
        package=json.loads((root/'input'/slug/'study_package.json').read_text())
        before=copy.deepcopy(package['glossary']);groups=glossary_unit_groups(package)
        assert any(title.startswith('Unit ') for title,_ in groups),slug
        assert sum(len(rows) for _,rows in groups)==len(before),slug
        assert package['glossary']==before
