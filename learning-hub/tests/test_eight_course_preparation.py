"""Exercise the actual source candidate preparer with all eight approved courses.

This proves candidate scoping only; no gateway or private member is created.
"""
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

ROOT=Path(__file__).parents[1]


def load(monkeypatch,name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);monkeypatch.setitem(sys.modules,name,module);spec.loader.exec_module(module)
    return module


@pytest.fixture
def prep(monkeypatch,tmp_path):
    vocabulary=load(monkeypatch,'course_vocabulary_fixture',ROOT/'backend/course_catalog.py')
    service=types.ModuleType('backend.service');service.COURSES=vocabulary.COURSES
    monkeypatch.setitem(sys.modules,'backend.service',service)
    module=load(monkeypatch,'existing_course_preparer',ROOT/'prepare_install.py')
    source=tmp_path/'source';(source/'agents').mkdir(parents=True)
    (source/'backend').mkdir();(source/'backend/course_catalog.py').write_text('COURSES = ()\n')
    (source/'mcp').mkdir();(source/'mcp/course.py').write_text('# launch fixture only\n')
    (source/'mcp/conductor.py').write_text('# conductor launch fixture only\n')
    (source/'app.json').write_text(json.dumps({'name':'learning-hub','agents':[f'agents/{c}.json' for c in vocabulary.COURSES]+[f'agents/{a}.json' for a in module.APP_AGENTS]}))
    for agent,scope in module.APP_AGENTS.items():
        (source/'agents'/f'{agent}.json').write_text(json.dumps({'name':agent,'tools':list(scope['tools']),
            'allowedTools':list(scope['allowedTools']),'prompt':'Fixture app agent','resources':[]}))
    for cid in vocabulary.COURSES:
        spec={'name':cid,'tools':['@learning-hub:'+cid],'allowedTools':['@learning-hub:'+cid],
              'prompt':'Fixture tutor','resources':[]}
        (source/'agents'/f'{cid}.json').write_text(json.dumps(spec))
    (source/'data').mkdir();(source/'data/private-progress.json').write_text('{"private":"must-not-copy"}')
    (source/'.team-candidates/stale').mkdir(parents=True)
    (source/'.team-candidates/stale/private-draft.json').write_text('{"private":"old-candidate"}')
    ambient=tmp_path/'ambient.json'
    ambient.write_text(json.dumps({'mcpServers':{'unrelated':{'command':'sensitive-command','env':{'TEST_SECRET':'fixture-sensitive'}}}}))
    dest=source/'data/candidate';installed=tmp_path/'installed/learning-hub'
    return module,vocabulary,source,dest,installed,ambient


def test_existing_preparer_handles_eight_namespaced_course_candidates(prep):
    module,vocab,source,dest,installed,ambient=prep
    result=module.prepare(source,dest,installed,ambient)
    assert result['course_count']==11 and result['activated'] is False
    app=json.loads((dest/'app.json').read_text());assert len(app['mcpServers'])==12  # 11 courses + conductor
    assert result['app_agent_count']==2
    assert app['mcpServers']['conductor']['args']==[str(installed/'mcp/conductor.py')]
    for cid in vocab.COURSES:
        spec=json.loads((dest/'agents'/f'{cid}.json').read_text())
        assert spec['name']=='learning-hub--'+cid
        assert spec['tools']==spec['allowedTools']==['@learning-hub:'+cid]
        assert app['mcpServers'][cid]['args']==[str(installed/'mcp/course.py'),'--course',cid]
        for other in set(vocab.COURSES)-{cid}:
            assert spec['mcpServers']['learning-hub:'+other]['disabled'] is True
        assert spec['mcpServers']['unrelated']['disabled'] is True
        assert spec['mcpServers']['learning-hub:conductor']['disabled'] is True
        assert 'fixture-sensitive' not in json.dumps(spec)
        assert 'sensitive-command' not in json.dumps(spec)
    assert not (dest/'data/private-progress.json').exists()
    assert not (dest/'.team-candidates').exists()
    assert not installed.exists()


def test_original_ambient_configuration_is_unchanged(prep):
    module,vocab,source,dest,installed,ambient=prep;before=ambient.read_bytes()
    module.prepare(source,dest,installed,ambient)
    assert ambient.read_bytes()==before
    assert (source/'data/private-progress.json').read_text()=='{"private":"must-not-copy"}'


def test_bad_ambient_shape_fails_before_copy(prep):
    module,vocab,source,dest,installed,ambient=prep;ambient.write_text('{"mcpServers":false}')
    with pytest.raises(ValueError):module.prepare(source,dest,installed,ambient)
    assert not dest.exists()


def test_earlier_candidate_not_overwritten(prep):
    module,vocab,source,dest,installed,ambient=prep;dest.mkdir()
    with pytest.raises(ValueError,match='already exists'):module.prepare(source,dest,installed,ambient)
