import copy,json
from pathlib import Path
import pytest
from tools.lexical_completion import make,errors
from tools.german_lexical import project
from tools.prepare_lexical_completion import dictionary_fields,field,derive_verb
from tools.claim_evidence import field_inventory
from tools.german_catalogue import Catalogue,group,row_values
ROOT=Path(__file__).resolve().parents[1]


def sample_page(body):
    return {'revisions':[{'revid':123,'slots':{'main':{'content':'== Test ({{Sprache|Deutsch}}) ==\n'+body}}}]}


def test_explicit_absence_is_not_confused_with_a_missing_table_value():
    item={'lemma':'das Test','part_of_speech':'noun'}
    absent=dictionary_fields(item,sample_page('{{Deutsch Substantiv Übersicht\n|Nominativ Plural=—\n}}'))
    missing=dictionary_fields(item,sample_page('{{Deutsch Substantiv Übersicht\n|Genus=n\n}}'))
    assert 'No ordinary plural' in absent['plural']['value']
    assert absent['plural']['basis_type']=='dictionary-transcription'
    assert not missing


def test_comparison_variants_survive_and_use_am_for_predicative_superlative():
    item={'lemma':'krank','part_of_speech':'adjective'}
    text='{{Deutsch Adjektiv Übersicht\n|Komparativ=kränker\n|Komparativ*=kranker\n|Superlativ=kränksten\n|Superlativ*=kranksten\n}}'
    got=dictionary_fields(item,sample_page(text))
    assert got['comparative']['value']=='kränker / kranker'
    assert got['superlative']['value']=='am kränksten / am kranksten'


def test_model_scope_is_labelled_not_promoted_to_independent_review():
    item={'term':'lernen','pos':'verb','meaning':'learn','example':'Ich lerne.'}
    fields={'government':field('etwas lernen (Akkusativ)','author-construction-analysis','Reviewed the stated example only.')}
    item['lexical_completion']=make(item,fields)
    result=project(item)
    assert result['values']['government']=='etwas lernen (Akkusativ)'
    assert result['origins']['government']=='author-construction-analysis'
    assert 'government' not in result['reviewed_fields']
    item['example']='A changed construction'
    assert errors(item)


@pytest.mark.parametrize('value',['unknown','Not supplied — review needed','pending'])
def test_placeholders_cannot_make_a_metadata_counter_green(value):
    with pytest.raises(ValueError):make({'term':'x'}, {'plural':field(value,'author-construction-analysis','Reason')})


def test_dictionary_source_and_self_certification_are_checked():
    item={'term':'x'}
    with pytest.raises(ValueError):make(item,{'plural':field('die x','dictionary-transcription','table')})
    with pytest.raises(ValueError):make(item,{'plural':{**field('die x','grammar-inference','rule'),'independently_verified':True}})


def test_infinitive_spelling_does_not_create_a_separability_claim():
    assert not derive_verb({'lemma':'newword','part_of_speech':'verb','forms':{}},{})


def test_supplement_values_remain_in_the_factual_review_inventory():
    package={'units':[{'lexical_completion':{'fields':{'government':{'value':'a claim','basis':'not another claim'}}}}]}
    inventory=field_inventory(package)
    assert list(inventory.values())==['a claim']


def test_all_canonical_required_properties_are_present_with_traceable_types():
    rows=[json.loads(line) for p in (ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl') for line in p.read_text().splitlines() if line]
    assert len(rows)==3590
    assert all(not project(r)['missing'] and not project(r)['errors'] for r in rows)
    supplements=[r for r in rows if r.get('lexical_completion')]
    assert len(supplements)==909
    assert {v['basis_type'] for r in supplements for v in r['lexical_completion']['fields'].values()}=={'dictionary-transcription','author-construction-analysis','grammar-inference'}


def test_plural_only_entry_is_not_labelled_feminine_singular():
    rows=[json.loads(line) for p in (ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl') for line in p.read_text().splitlines() if line]
    item=next(r for r in rows if r['lemma']=='die Lohnnebenkosten')
    values=project(item)['values']
    assert 'plural' in values['article'] and 'no singular gender' in values['gender']


def test_finite_forms_and_ascii_aliases_are_not_counted_as_new_infinitives():
    package=json.loads((ROOT/'input/german_a1_b2_researched/study_package.json').read_text())
    cat=Catalogue(package);report=cat.report()
    assert report['valid'],report['errors']
    assert report['headword_entries']==3648
    assert report['levels']['A2']['finite_form_entries']==11
    assert report['levels']['A2']['spelling_alias_entries']==3
    item=next(r for r in cat.rows if r['term']=='waren')
    assert group(item)=='finite'
    assert 'sein' in row_values(item,cat)[0][1]
