import copy,json
from pathlib import Path
import pytest
from tools.lexical_completion import make,errors
from tools.german_lexical import audit,entries,project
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
    assert len(supplements)==919
    assert {v['basis_type'] for r in supplements for v in r['lexical_completion']['fields'].values()}=={
        'dictionary-transcription','author-construction-analysis','grammar-inference','scoped-reference-review',
    }


def test_plural_only_entry_is_not_labelled_feminine_singular():
    rows=[json.loads(line) for p in (ROOT/'knowledge/german-a1-b2/lexicon').glob('*.jsonl') for line in p.read_text().splitlines() if line]
    item=next(r for r in rows if r['lemma']=='die Lohnnebenkosten')
    values=project(item)['values']
    assert 'plural' in values['article'] and 'no singular gender' in values['gender']


def test_finite_forms_and_ascii_aliases_are_not_counted_as_new_infinitives():
    package=json.loads((ROOT/'input/german_a1_b2_researched/study_package.json').read_text())
    cat=Catalogue(package);report=cat.report()
    assert report['valid'],report['errors']
    assert report['headword_entries']==3644
    assert report['levels']['A2']['earlier_level_review_entries']==2
    assert report['levels']['A2']['same_level_review_entries']==3
    assert report['levels']['A2']['finite_form_entries']==11
    assert report['levels']['A2']['spelling_alias_entries']==3
    item=next(r for r in cat.rows if r['term']=='waren')
    assert group(item)=='finite'
    assert 'sein' in row_values(item,cat)[0][1]


def test_rat_keeps_the_advice_sense_in_the_canonical_row_and_published_sources():
    lexicon=ROOT/'knowledge/german-a1-b2/lexicon/a2.jsonl'
    headword='de.a2.0199.rat'
    source=next(row for row in map(json.loads,lexicon.read_text().splitlines()) if row['id']==headword)
    sources=[source]
    for slug,expected_count in [('german_a2',2),('german_a1_b2_researched',3)]:
        package=json.loads((ROOT/'input'/slug/'study_package.json').read_text())
        found=[row for _,row in entries(package) if row.get('term')=='der Rat' and row.get('meaning')=='advice']
        assert len(found)==expected_count
        sources.extend(found)
    for item in sources:
        projected=project(item)
        assert not projected['missing'] and not projected['errors']
        assert 'Ohne Plural' in projected['values']['plural']
        assert 'Die Pluralform „Ratschläge“ gehört zum Lemma „Ratschlag“.' in projected['values']['number_scope']
        assert projected['origins']['plural']=='scoped-reference-review'


def test_specialist_c1_lesson_and_bank_use_the_same_complete_sense_metadata():
    package=json.loads((ROOT/'knowledge/learning-hub/programs/german-c1/study_package.json').read_text())
    report=audit(package)
    assert report['metadata_complete'] and report['errors']==[]
    groups={}
    for _,item in entries(package):
        groups.setdefault(item['id'],[]).append(item)
    assert all(len(rows)==2 and rows[0]==rows[1] for rows in groups.values())
    modal=project(groups['dec1.c1.bec9ec3491'][0])
    assert 'Konjunktiv II' in modal['values']['verb_role']
    assert 'Ersatzinfinitiv' in modal['values']['partizip_ii']
    assert '%' not in groups['dec1.c1.bec9ec3491'][0]['meaning']
    assert groups['dec1.c1.d34507dd84'][0]['meaning']=='intentional or deliberate (legal context)'

def test_reviewed_noun_forms_and_spelling_survive_in_learner_projections():
    canonical=ROOT/'knowledge/german-a1-b2/lexicon'
    rows={row['id']:row for level in ('a1','a2','b1','b2')
          for row in map(json.loads,(canonical/f'{level}.jsonl').read_text().splitlines())}
    expected={
        'de.a1.0107.alter':'das Alter',
        'de.a2.0100.fieber':'das Fieber',
        'de.a2.0238.husten':'der Husten',
        'de.a2.0239.schnupfen':'der Schnupfen',
    }
    for word_id,term in expected.items():
        assert rows[word_id]['lemma']==term
        assert 'Ohne gewöhnlichen Plural' in project(rows[word_id])['values']['plural']
    for word_id,plural in (
        ('de.a1.0117.eltern','die Eltern'),('de.a1.0149.leute','die Leute'),
        ('de.b1.0572.daten','die Daten'),
    ):
        values=project(rows[word_id])['values']
        assert values['plural']==plural
        assert 'plural' in values['article']
    assert rows['de.a1.0342.broetchen']['lemma']=='das Brötchen'
    assert 'Käse' in rows['de.a1.0327.m-gen']['example']
    assert rows['de.a2.0010.schliesslich']['lemma']=='schließlich'
    for word_id,row in rows.items():
        parts=word_id.split('.')
        if parts[1]=='b1' and parts[2].isdigit() and 628<=int(parts[2])<=643:
            assert row['lemma'].split(' ')[0]==row['forms']['article_or_gender']

    specialist=json.loads((ROOT/'knowledge/learning-hub/programs/german-c1/study_package.json').read_text())
    forms={
        'dec1.c1.64bdf8cbdb':'Höchststände','dec1.c1.0817001e03':'Hausarbeiten',
        'dec1.c1.referat':'Referate','dec1.c1.b1bc4e9496':'Prüfungsämter',
        'dec1.c1.tutorium':'Tutorien',
    }
    for word_id,plural in forms.items():
        matches=[item for _,item in entries(specialist) if item['id']==word_id]
        assert len(matches)==2
        assert all(project(item)['values']['plural']==plural for item in matches)
    for _,item in entries(specialist):
        if item['term']=='sofern':
            assert 'sofern es alle Prüfungen besteht' in item['example']

    for slug in ('german_b2','german_a1_b2_researched'):
        package=(ROOT/'input'/slug/'study_package.json').read_text()
        assert 'beschlieÞ' not in package
        assert 'beschließend' in package

def test_reviewed_lexical_forms_keep_their_exact_senses_and_spelling():
    directory=ROOT/'knowledge/german-a1-b2/lexicon'
    rows={row['id']:row for level in ('a1','a2','b2')
          for row in map(json.loads,(directory/f'{level}.jsonl').read_text().splitlines())}
    forms={
        'de.a2.0088.frueher':'früher',
        'de.a2.0095.moeglichkeit':'die Möglichkeit',
        'de.a2.0101.erkaeltung':'die Erkältung',
        'de.a2.0102.muede':'müde',
        'de.a2.0104.nervoes':'nervös',
        'de.a2.0106.pruefung':'die Prüfung',
        'de.a2.0109.noetig':'nötig',
        'de.a2.0110.moeglich':'möglich',
    }
    assert all(rows[word_id]['lemma']==term for word_id,term in forms.items())
    assert project(rows['de.a1.0338.fruehstueck'])['values']['plural']=='die Frühstücke'
    assert 'gebären' in rows['de.a2.0113.geboren']['meaning']
    for word_id in ('de.a2.0096.lust','de.a2.0099.pech','de.b2.0871.bundesrat'):
        assert project(rows[word_id])['values']['plural']=='Ohne Plural in dieser Bedeutung'
        assert 'plural' not in rows[word_id].get('dictionary_forms',{})
    for word_id in ('de.a2.0110.moeglich','de.a2.0319.m-glich'):
        values=project(rows[word_id])['values']
        assert 'literal use' in values['comparative'] and 'literal use' in values['superlative']
    assert project(rows['de.a2.0103.aufgeregt'])['values']['superlative']=='am aufgeregtesten'
    assert rows['de.a2.0102.muede']['review_of']=='de.a1.0189.m-de'
    assert rows['de.a2.0319.m-glich']['review_of']=='de.a2.0110.moeglich'
