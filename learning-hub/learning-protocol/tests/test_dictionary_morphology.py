import copy
import hashlib
import json
from pathlib import Path
import pytest
from tools.wiktionary_morphology import morphology, clean, bare_title, extract_record
from tools.curriculum_coverage import audit, capability_binding

VERB='''== lernen ({{Sprache|Deutsch}}) ==
=== {{Wortart|Verb|Deutsch}} ===
{{Deutsch Verb Übersicht
|Präsens_er, sie, es=lernt
|Präteritum_ich=lernte
|Partizip II=gelernt
|Hilfsverb=haben
}}
'''


def test_extracts_actual_forms_without_suffix_inference():
    result,reason=morphology(VERB,'verb')
    assert result['partizip_ii']=='gelernt' and result['present_3sg']=='lernt'
    assert 'separability' not in result and 'reflexivity' not in result


def test_multiple_sense_tables_are_not_silently_collapsed():
    other=VERB.replace('gelernt','abweichend')
    forms,reason=morphology(VERB+other,'verb')
    assert not forms and 'multiple' in reason


def test_foreign_language_template_is_not_imported():
    assert not morphology(VERB.replace('Sprache|Deutsch','Sprache|Niederländisch'),'verb')[0]


@pytest.mark.parametrize('value',['{{unresolved}}','<script>bad</script>','—','?', 'x'*161])
def test_unresolved_markup_is_withheld(value):
    assert clean(value) is None


def test_simple_links_are_decoded_as_data():
    assert clean('[[lernen|lernt]]')=='lernt'
    assert clean('[[gelernt]]')=='gelernt'


def test_only_bare_public_lemmas_enter_queries():
    assert bare_title({'lemma':'der Tisch'})=='Tisch'
    assert bare_title({'lemma':'sich freuen'})=='freuen'
    assert bare_title({'lemma':'an etwas arbeiten'}) is None
    assert bare_title({'lemma':'X|private input'}) is None


def test_source_revision_is_recorded_and_missing_flags_are_not_guessed():
    page={'title':'lernen','revisions':[{'revid':123,'slots':{'main':{'content':VERB}}}]}
    result=extract_record({'lemma':'lernen','part_of_speech':'verb'},page)
    evidence=result['dictionary_evidence']['sources'][0]
    assert evidence['revision']==123 and evidence['url'].endswith('oldid=123')
    assert evidence['raw_sha256']==hashlib.sha256(VERB.encode()).hexdigest()
    assert 'separability' not in result['dictionary_forms']


def test_strict_new_german_contract_rejects_missing_word_forms():
    package={'meta':{'target_language':'de','lexical_policy':'require-complete'},
             'units':[{'sections':[{'number':'1.1','vocabulary':[{'term':'lernen','pos':'verb'}]}]}]}
    report=audit(package)
    assert not report['valid'] and any('metadata is incomplete' in e for e in report['errors'])


def test_unresolved_alternative_is_not_dropped_to_make_a_single_answer():
    source=VERB.replace('|Partizip II=gelernt','|Partizip II=gelernt\n|Partizip II*={{unresolved|variant}}')
    forms,_=morphology(source,'verb')
    assert 'partizip_ii' not in forms


def test_declared_implemented_coding_skill_needs_the_full_program():
    package={'units':[{'sections':[{'number':'1.1','explanation':'Text'}]}],
        'coverage_requirements':{'version':'course-coverage-v1','scope':'One','target':'Build',
         'limitations':['One task'],'capabilities':[{'id':'X','status':'implemented','sections':['1.1'],
          'outcome':'Implement a model','assessment':'Run a complete test','requires_code':True,
          'implementation_ids':['missing']}]}}
    report=audit(package)
    assert not report['valid'] and any('full implementation' in x for x in report['errors'])


def test_dictionary_provenance_is_bound_to_actual_values():
    from tools.german_lexical import project, dictionary_binding
    page={'title':'lernen','revisions':[{'revid':123,'slots':{'main':{'content':VERB}}}]}
    record=extract_record({'lemma':'lernen','part_of_speech':'verb'},page)
    item={'term':'lernen','pos':'verb','meaning':'learn',**{k:record[k] for k in ('dictionary_forms','dictionary_evidence')}}
    item['dictionary_evidence']['binding_sha256']=dictionary_binding(item,item['dictionary_forms'],item['dictionary_evidence'])
    assert not project(item)['errors']
    item['dictionary_forms']['partizip_ii']='gelernet'
    assert project(item)['errors']
