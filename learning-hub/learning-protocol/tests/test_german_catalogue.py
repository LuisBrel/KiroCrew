"""The same declared lexical records must appear in every relevant output surface."""
import copy
import json
from pathlib import Path
import pytest
from docx import Document
from tools.german_catalogue import Catalogue,normalized,render_glossary,render_grouped,item_anchor,row_values,group
from tools.german_lexical import project
from tools.curriculum_coverage import audit

ROOT=Path(__file__).resolve().parents[1]


def specimen():
    verb={'id':'verb.make','term':'machen','pos':'verb','meaning':'to make','level':'A1',
          'principal_parts':'macht – machte – gemacht','auxiliary':'haben','separable':False,'reflexive':False,
          'lexical_details':{'inflection_class':'weak','verb_role':'lexical','government':'etwas machen'}}
    form={'id':'form.made','term':'gemacht','pos':'participle','meaning':'made (past participle of machen)',
          'level':'A2','base_lexical_id':'verb.make'}
    noun={'id':'noun.house','term':'das Haus','pos':'noun','meaning':'house','level':'A1','gender':'das','plural':'die Häuser'}
    return {'meta':{'target_language':'de','lexical_layout':'level-wordclass-v2','lexical_levels':['A1','A2']},
      'glossary':[{'term':'gemacht','definition':form['meaning']},{'term':'das Haus','definition':'house'}],
      'units':[],'lexical_inventory':{'A1':['verb.make','noun.house'],'A2':['form.made']},
      'reference_sections':[{'id':'DE-LEXICON-A1','lexicon':[verb,noun]}, {'id':'DE-LEXICON-A2','lexicon':[form]}]}


def test_participle_uses_explicit_base_forms_and_auxiliary():
    package=specimen();cat=Catalogue(package);form=cat.by_id['form.made']
    cells,base=row_values(form,cat)
    assert base['id']=='verb.make'
    assert 'machen' in cells[1] and 'gemacht' in cells[2] and 'haben' in cells[2]
    assert 'Separable' in cells[3] and 'Reflexive' in cells[3]
    assert not cat.report()['unlinked_participles']


def test_glossary_contains_grammatical_columns_not_a_lossy_two_column_copy():
    package=specimen();before=copy.deepcopy(package);doc=Document()
    render_glossary(doc,package,Catalogue(package))
    headers=[c.text for table in doc.tables for c in table.rows[0].cells]
    text='\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert 'Partizip II / auxiliary' in headers and 'Article / gender' in headers
    assert 'Plural' in headers and 'die Häuser' in text and 'neuter' in text
    assert all(g['definition'] in text for g in package['glossary'])
    assert package==before


def test_german_distinct_spelling_is_not_collapsed():
    assert normalized('Maße')!=normalized('Masse')
    assert normalized(' A\u0308pfel ')==normalized('Äpfel')


def test_missing_declared_entry_fails_before_rendering():
    package=specimen();package['reference_sections'][0]['lexicon'].pop()
    cat=Catalogue(package)
    assert any('inventory differs' in e for e in cat.errors)
    assert not audit(package)['valid']


def test_repeated_introduction_and_missing_level_fail():
    package=specimen();duplicate=copy.deepcopy(package['reference_sections'][0]['lexicon'][0])
    duplicate.update(id='another',level='A2')
    package['reference_sections'][1]['lexicon'].append(duplicate)
    assert any('Duplicate introduction' in e for e in Catalogue(package).errors)
    package=specimen();package['reference_sections'].pop()
    assert Catalogue(package).errors


def test_false_participle_link_is_not_guessed():
    package=specimen();package['reference_sections'][1]['lexicon'][0]['base_lexical_id']='noun.house'
    assert any('participle/base' in e for e in Catalogue(package).errors)
    assert not audit(package)['valid']


def test_same_spelling_verb_and_participle_resolves_from_source_meaning():
    package=specimen();verb=package['reference_sections'][0]['lexicon'][0]
    form=package['reference_sections'][1]['lexicon'][0]
    verb['term']='vergessen';verb['meaning']='to forget'
    form['term']='vergessen';form['meaning']='forgotten (past participle of vergessen)'
    cat=Catalogue(package)
    assert cat.lookup('vergessen') is None
    assert cat.resolve({'term':'vergessen','definition':form['meaning']})['id']=='form.made'
    assert cat.base_verb(form)['id']=='verb.make'


def test_review_entry_is_not_counted_as_new_headword():
    package=specimen();early={'id':'early','term':'später','pos':'adverb','meaning':'later','level':'A1'}
    later={**early,'id':'review','term':'spaeter','level':'A2','review_of':'early'}
    package['reference_sections'][0]['lexicon'].append(early)
    package['reference_sections'][1]['lexicon'].append(later)
    package['lexical_inventory']['A1'].append('early');package['lexical_inventory']['A2'].append('review')
    report=Catalogue(package).report()
    assert report['valid'] and report['levels']['A2']['headword_entries']==0
    assert report['levels']['A2']['earlier_level_review_entries']==1
    assert report['levels']['A2']['participle_form_entries']==1


def test_all_actual_level_banks_and_form_links_are_complete_as_inventories():
    for slug in ('german_a1','german_a2','german_b1','german_b2','german_a1_b2_researched'):
        package=json.loads((ROOT/'input'/slug/'study_package.json').read_text())
        cat=Catalogue(package);report=cat.report()
        assert report['valid'],report['errors']
        assert not report['unlinked_participles']
        assert not report['unlinked_glossary']
        assert report['entry_count']==sum(len(ids) for ids in package['lexical_inventory'].values())
        assert report['universal_cefr_vocabulary_complete'] is False
        assert report['missing_metadata_entries']==0  # Required data now supplied; independent factual review remains separate.


def test_new_base_entries_have_all_required_properties():
    from tools.add_german_base_verbs import additions
    records=additions()
    assert len(records)==16
    for record in records:
        result=project(record)
        assert not result['missing'] and not result['errors']
        assert record['example'] and record['example_translation']


def test_organizing_is_idempotent_and_keeps_original_glossary_definitions():
    from tools.prepare_german_catalogue import apply,adapt_record
    canonical=[adapt_record(json.loads(line)) for p in (ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl') for line in p.read_text().splitlines() if line]
    package=json.loads((ROOT/'input/german_a1_b2_researched/study_package.json').read_text());before=copy.deepcopy(package)
    organized=apply(package,canonical)
    assert organized==apply(organized,canonical)
    assert organized['glossary']==before['glossary'] and package==before

def test_repeated_same_level_record_preserves_the_original_headword_and_sense():
    package=specimen()
    bank=package['reference_sections'][1]
    headword={'id':'tired','term':'müde','pos':'adjective','meaning':'tired','level':'A2'}
    repeated={**headword,'id':'tired.practice','review_of':'tired','example':'Ich war schon müde.'}
    bank['lexicon'].extend((headword,repeated))
    package['lexical_inventory']['A2'].extend(('tired','tired.practice'))

    catalogue=Catalogue(package)
    report=catalogue.report()
    assert report['valid'],report['errors']
    assert report['levels']['A2']['headword_entries']==1
    assert report['levels']['A2']['same_level_review_entries']==1
    assert catalogue.lookup('müde')['id']=='tired'
    assert catalogue.all_by_id['tired.practice']['example']=='Ich war schon müde.'

    repeated['meaning']='uninterested'
    assert any('original headword and sense' in error for error in Catalogue(package).errors)
