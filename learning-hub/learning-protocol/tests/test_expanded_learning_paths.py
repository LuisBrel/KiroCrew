import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import pytest
from tools.expand_german_vocabulary import records,canonical
from tools.german_lexical import project

ROOT=Path(__file__).resolve().parents[1]


def async_lab():
    path=ROOT/'knowledge/python-zero-to-ai/implementation-labs/bounded_jobs.py'
    spec=importlib.util.spec_from_file_location('bounded_fixture',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def test_new_vocabulary_is_complete_unique_and_translated():
    values=records()
    assert len(values)==23 and len({v['id'] for v in values})==23
    assert len({v['term'] for v in values})==23
    for value in values:
        report=project(value)
        assert not report['missing'] and not report['errors'],value['term']
        assert value['example'] and value['example_translation']
        assert not project(canonical(value))['errors']


def test_all_new_nouns_have_explicit_gender_and_plural():
    nouns=[v for v in records() if v['pos']=='noun'];assert len(nouns)==19
    assert all(project(v)['values']['gender'] and project(v)['values']['plural'] for v in nouns)


def test_async_demo_has_no_hidden_task_leak():
    r=async_lab().demo()
    assert r['ordered_results'] and r['bounded_active_jobs']
    assert r['timeout_visible'] and r['cancelled_children_joined']


@pytest.mark.parametrize('workers,capacity,deadline',[(0,1,.1),(True,1,.1),(2,0,.1),(2,1,0),(2,1,float('nan'))])
def test_async_bounds_are_enforced(workers,capacity,deadline):
    m=async_lab()
    async def operation(value):return value
    with pytest.raises(ValueError):asyncio.run(m.run_jobs([1],operation,workers=workers,capacity=capacity,deadline=deadline))


def test_failed_worker_cancels_a_blocked_producer():
    m=async_lab()
    async def check():
        before=set(asyncio.all_tasks())
        async def fail(value):
            await asyncio.sleep(0)
            raise RuntimeError('fixture failure')
        with pytest.raises(ExceptionGroup):
            async with asyncio.timeout(2):
                await m.run_jobs(list(range(128)),fail,workers=1,capacity=1)
        assert set(asyncio.all_tasks())==before
    asyncio.run(check())


def test_no_input_produces_no_results_and_no_active_work():
    m=async_lab()
    async def identity(value):return value
    assert asyncio.run(m.run_jobs([],identity))['results']==[]


def test_lexicon_reexport_preserves_existing_ids_when_new_words_are_added(tmp_path,monkeypatch):
    from tools import build_learning_extensions as exporter
    inputs=tmp_path/'input';knowledge=tmp_path/'knowledge'
    for level in ('a1','a2','b1','b2'):
        folder=inputs/('german_'+level);folder.mkdir(parents=True)
        words=[{'term':'die Blume','meaning':'flower','pos':'noun','gender':'die','plural':'die Blumen'},
               {'term':'der Tisch','meaning':'table','pos':'noun','gender':'der','plural':'die Tische','id':'do-not-replace-prior-id'}] if level=='a1' else []
        (folder/'study_package.json').write_text(json.dumps({'units':[{'number':'1','title':'Test',
            'sections':[{'number':'1.1','title':'Words','vocabulary':words}]}]}))
    lexicon=knowledge/'german-a1-b2/lexicon';lexicon.mkdir(parents=True)
    prior={'id':'de.a1.stable.table','normalized_lemma':'tisch','level_intro':'A1'}
    (lexicon/'a1.jsonl').write_text(json.dumps(prior)+'\n')
    monkeypatch.setattr(exporter,'INPUT',inputs);monkeypatch.setattr(exporter,'KNOWLEDGE',knowledge)
    exporter.export_german()
    rows=[json.loads(x) for x in (lexicon/'a1.jsonl').read_text().splitlines()]
    assert next(x for x in rows if x['normalized_lemma']=='tisch')['id']=='de.a1.stable.table'


def test_general_german_c1_models_keep_source_facts_and_modal_scope():
    course=json.loads((ROOT/'input/german_a1_b2_researched/study_package.json').read_text())
    sections={section['number']:section for unit in course['units'] if unit['title'].startswith('C1 -')
              for section in unit['sections']}

    def first(lesson):
        return sections[lesson]['practice_problems'][0]

    meeting=first('26.1')['answer']
    assert all(word in meeting for word in ('Arbeitsgruppe','Anhörung','schriftlichen Einwand',
                                             'von diesem glaubwürdigen Zeugen','Einwendung bleibt davon unberührt'))
    assert 'Ausschuss' not in meeting and 'hört' not in meeting

    decision=first('26.2')['answer']
    assert 'Nach der Prüfung kann die Verwaltung über Ihren Antrag entscheiden' in decision
    assert 'no instruction for a missing attachment' in decision
    assert 'entscheidet sie über den Antrag' not in sections['26.2']['explanation']

    agreement=first('28.2')['answer']
    assert 'von keiner Seite bestätigt' in agreement
    assert 'beide bestätigt' not in agreement

    review=first('30.1')['answer']
    assert 'könnte' in review and 'Laut Rezension fielen drei Proben aus' in review
    assert 'geriet' not in review

    assert 'Zeitpunkt des Neustarts' in first('27.1')['answer']
    assert 'vierwöchigen Testphase die mittlere Wartezeit' in first('27.2')['answer']
    assert 'bis Mittwoch mitteilen' not in first('28.1')['answer']
    assert '28 June at 14:10' in first('29.2')['problem'] and '28. Juni um 14:10 Uhr' in first('29.2')['answer']
    assert all(name in first('30.2')['problem'] for name in ('Frau Weber','Herr Nowak'))
    assert 'noch nicht bestätigt' in first('31.1')['answer']

def test_general_c1_rendered_method_cards_follow_corrected_source_models():
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_section

    root=ROOT/'input/german_a1_b2_researched'
    package=json.loads((root/'study_package.json').read_text())
    sidecar=json.loads((root/'method_cards.json').read_text())
    lessons={s['number']:s for u in package['units'] if u['title'].startswith('C1 -') for s in u['sections']}
    cards={c['section']:c for c in sidecar['cards'] if c['section'] in lessons}
    assert len(cards)==len(lessons)==11
    for number,card in cards.items():
        if number=='29.1':
            assert 'one site and uncertain capacity' in card['example']['answer']
            continue
        primary=lessons[number]['practice_problems'][0]
        assert card['example']['answer']==primary['answer']
        assert card['example']['task']==primary['problem']

    view=learner_view(package,course_type='language')
    meeting=render_section(view,'s-26-1')
    assert 'Der Ausschuss hört einem glaubwürdigen Zeugen zu' not in meeting
    assert 'Die Arbeitsgruppe bezieht sich auf den schriftlichen Einwand' in meeting
    assert 'adds a new witness statement' in lessons['26.1']['voice_activity']
    report=lessons['27.1']['practice_problems'][1]
    assert 'Wir werden die Freigabe' in report['problem']
    assert 'sie würden die Freigabe' in report['answer']
    service=render_section(view,'s-26-2')
    assert 'meldet sich die Verwaltung' not in service
    assert 'Nach der Prüfung entscheidet die Verwaltung.' not in service
    assert 'Fehlt eine Anlage, bleibt das weitere Vorgehen im Hinweis offen' in service
    negotiation=render_section(view,'s-28-2')
    assert 'Einen Test am Dienstag haben beide bestätigt' not in negotiation
    assert 'Für Donnerstag fehlt noch eine Zusage.' not in negotiation
    assert 'Das vorgeschlagene Wechselmodell ist von keiner Seite bestätigt' in negotiation
    permission='Bei nachgewiesenem technischem Ausfall kann das Büro eine Nachreichung zulassen.'
    notice=render_section(view,'s-29-2')
    assert permission in notice
    assert 'Das Büro kann eine Nachreichung zulassen.' not in notice
    card=cards['29.2']
    assert permission in card['pattern'] and permission in card['sheet']
    assert permission in card['example']['lines']
    review=render_section(view,'s-30-1')
    assert 'Der Ablauf geriet ins Stocken' not in review
    assert 'Laut Rezension fielen drei Proben aus' in review


def test_b2_recap_and_method_card_preserve_passive_modal_scope():
    from tools.guide_html.learner_view import learner_view
    from tools.guide_html.render import render_section

    root=ROOT/'input'
    general=root/'german_a1_b2_researched'
    possibility='Der Fehler ist leicht zu beheben.'
    obligation='Der Fehler ist bis Freitag zu beheben.'
    for package_path,number in (
        (general/'study_package.json','23.2'),
        (root/'german_b2/study_package.json','4.2'),
    ):
        package=json.loads(package_path.read_text())
        unit=next(u for u in package['units'] if any(s['number']==number for s in u['sections']))
        section=next(s for s in unit['sections'] if s['number']==number)
        recall=next(q for q in section['recall_questions'] if 'Der Fehler kann behoben werden' in q['question'])
        test=next(q for q in unit['unit_self_test'] if 'Der Fehler kann behoben werden' in q['question'])
        for answer in (recall['answer'],test['answer']):
            assert possibility in answer and obligation in answer
            assert 'Leicht ist eine Zusatzinformation' in answer
            assert 'Der Fehler ist zu beheben.' not in answer
        view=learner_view(package,course_type='language')
        page=render_section(view,'s-'+number.replace('.','-'))
        assert 'Passiversatzformen bei Möglichkeit und Notwendigkeit' in page
        assert possibility in page and obligation in page
        assert 'man + können + Infinitiv' in page
        assert 'four ways to say the same thing' not in page

    cards=json.loads((general/'method_cards.json').read_text())['cards']
    card=next(c for c in cards if c['id']=='DE-23.2')
    assert '„Das Problem ist leicht zu lösen“' in card['example']['answer']
    assert '„Das Problem ist bis Freitag zu lösen“' in card['example']['answer']
    assert 'Leicht ergänzt eine Information' in card['example']['answer']
