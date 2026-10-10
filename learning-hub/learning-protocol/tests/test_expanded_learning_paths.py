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
