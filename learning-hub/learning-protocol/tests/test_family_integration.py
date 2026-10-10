"""Real LearningHub + StateStore integration in temporary synthetic workspaces.

Only the external-tutor report module's two vocabulary constants are stubbed;
its unrelated report import workflow is not under test. Catalog fixtures for the
six existing subjects are intentionally minimal; no actual learner data is read.
"""
from __future__ import annotations
import ast
import copy
import hashlib
import importlib.util
import json
import sys
import types
from pathlib import Path
import pytest

ROOT=Path(__file__).parents[1]
FAMILIES=("interdisciplinary-knowledge", "communication-business")
OLD=("math-analysis", "computer-vision", "statistics", "artificial-intelligence", "german", "python")

@pytest.fixture
def subject(tmp_path,monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT/'scripts'))
    vocabulary=types.ModuleType('tutor_handoff')
    vocabulary.STAGES=['recognition','recall','explanation','guided-execution','independent-execution','transfer','delayed-retention']
    vocabulary.RESULTS={'pass','partial','fail','not-scored'}
    monkeypatch.setitem(sys.modules,'tutor_handoff',vocabulary)
    spec=importlib.util.spec_from_file_location('family_integration_subject',ROOT/'scripts/learning_hub.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    source=tmp_path/'source'; catalog=source/'knowledge/learning-hub';catalog.mkdir(parents=True)
    old={'courses':[{'id':cid,'title':cid,'topics':[{'id':cid+'.first','title':'Synthetic existing lesson'}]} for cid in OLD],
         'policy':{'mastery_automatic':False}}
    (catalog/'catalog.json').write_text(json.dumps(old))
    (catalog/'degree.json').write_text('{}')
    (catalog/'starter-artifacts.json').write_text(json.dumps({'artifacts':[],'scope':'authored-unverified','review':'unreviewed'}))
    monkeypatch.setattr(module,'ROOT',source);monkeypatch.setattr(module,'CATALOG',catalog/'catalog.json')
    return module,module.LearningHub(tmp_path/'learner'),old


def files(root):
    return {str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()}


def test_catalog_load_adds_two_families_without_creating_state(subject):
    mod,hub,old=subject
    assert list(hub.courses)==list(OLD)+list(FAMILIES)
    assert hub.catalog()['courses'][:6]==old['courses']
    assert not hub.root.exists()


def test_family_initialization_and_seeding_preserve_all_old_records(subject):
    mod,hub,old=subject
    for cid in OLD:
        hub.initialize(cid,'synthetic-learner')
        hub.import_starting_point(cid,cid+'.first','Keep this actual next action')
    snapshots={cid:files(hub.root/cid) for cid in OLD}
    for cid in FAMILIES:
        hub.initialize(cid,'synthetic-learner')
        first=hub.seed_starter_artifacts(cid)['artifacts']
        assert first and all(x['content_review']=='unreviewed' and x['mastery_evidence'] is False for x in first)
        again=hub.seed_starter_artifacts(cid)['artifacts']
        assert [a['id'] for a in first]==[a['id'] for a in again]
        assert len(hub.list_artifacts(cid)['artifacts'])==len(first)
        record=hub.resume(cid)
        assert not record['progress']['evidence']
        assert all(t['status']=='not-started' for t in record['progress']['topics'].values())
        assert hub._store(cid).verify()['ok'] is True
        assert hub.initialize(cid,'synthetic-learner')['status']=='already-initialized'
    assert snapshots=={cid:files(hub.root/cid) for cid in OLD}


@pytest.mark.parametrize('cid',FAMILIES)
def test_actual_source_hash_is_checked_before_source_state_write(subject,cid,tmp_path):
    mod,hub,_=subject;hub.initialize(cid,'synthetic-learner')
    source=tmp_path/'source.md';source.write_text('Authored unreviewed test text')
    before=files(hub.root/cid)
    with pytest.raises(ValueError,match='planning'):
        hub.register_source(cid,'guide',source,scope='authored-unverified',expected_sha256='0'*64)
    assert files(hub.root/cid)==before
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    hub.register_source(cid,'guide',source,scope='authored-unverified',expected_sha256=digest)
    assert hub.read_source(cid,'guide')['scope']=='authored-unverified'
    source.write_text('Changed after registration')
    with pytest.raises(ValueError,match='changed'):
        hub.read_source(cid,'guide')


@pytest.mark.parametrize('cid',FAMILIES)
def test_assisted_work_and_confirmation_are_not_mastery(subject,cid):
    mod,hub,_=subject;hub.initialize(cid,'synthetic-learner')
    topic=hub.courses[cid]['topics'][0]['id']
    session=hub.start_session(cid,topic,'Synthetic test')['session']['id']
    attempt=hub.record_attempt(cid,session,topic,'Actual synthetic learner work','pass',['One hint'])['attempt']
    assert attempt['confirmed'] is False
    assert hub.resume(cid)['progress']['evidence']==[]
    hub.confirm_attempt(cid,attempt['id'])
    evidence=hub.resume(cid)['progress']['evidence'][0]
    assert evidence['independent'] is False and evidence['mastery_certified'] is False
    with pytest.raises(ValueError,match='not available'):
        hub.dispatch('confirm_attempt',{'course_id':cid,'attempt_id':attempt['id']})
    with pytest.raises(ValueError,match='not available'):
        hub.dispatch('register_source',{})


def test_course_separation_and_owner_identity_still_apply(subject):
    mod,hub,_=subject
    for cid in FAMILIES:hub.initialize(cid,'synthetic-learner')
    with pytest.raises(ValueError,match='identity'):
        hub.initialize(FAMILIES[0],'different-owner')
    with pytest.raises(ValueError,match='belong'):
        hub.start_session(FAMILIES[0],hub.courses[FAMILIES[1]]['topics'][0]['id'],'foreign topic')
    assert not hub.resume(FAMILIES[0])['progress']['sessions']


@pytest.mark.parametrize('bad',[0,False,[],{},'not-a-sha'])
def test_malformed_expected_source_digest_does_not_write(subject,tmp_path,bad):
    mod,hub,_=subject;cid=FAMILIES[0];hub.initialize(cid,'synthetic-learner')
    p=tmp_path/'authored.md';p.write_text('Test content')
    before=files(hub.root/cid)
    with pytest.raises(ValueError):hub.register_source(cid,'guide',p,expected_sha256=bad)
    assert files(hub.root/cid)==before
