"""Course-family source isolation, catalog coverage and owner-registration tests."""
import copy
import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from tests.host_caps import symlink_to

ROOT=Path(__file__).parents[1]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod)
    return mod

family=load('family_courses',ROOT/'scripts/family_courses.py')
owner=load('register_family_sources_under_test',ROOT/'scripts/register_family_sources.py')
FAMILY=ROOT/'knowledge/learning-hub/curriculum-families.v1.json'


def catalog():return json.loads(FAMILY.read_text())

def base():return {'courses':[{'id':'math-analysis','topics':[{'id':'P0.1','status':'keep'}]}], 'policy':{'mastery_automatic':False}}

def save(tmp_path,value):
    p=tmp_path/'catalog.json';p.write_text(json.dumps(value));return p


def test_merger_does_not_mutate_or_replace_existing_courses():
    old=base();before=copy.deepcopy(old)
    out=family.merge_catalog(old,FAMILY)
    assert old==before
    assert out['courses'][0]==before['courses'][0]
    assert {c['id'] for c in out['courses'][1:]}==set(family.FAMILY_IDS)
    out['courses'][0]['topics'][0]['status']='changed'
    assert old==before


def test_both_routes_have_real_teaching_and_32_practice_tasks():
    data=catalog();assert sum(len(c['topics']) for c in data['courses'])==32
    for course in data['courses']:
        guide=ROOT/course['source_folder']/'guide.md'
        text=guide.read_text()
        assert course['mastery_automatic'] is False
        assert course['content_status']=='authored-starter-requires-review'
        assert course['review_policy']['automatic_scheduling'] is False
        assert text.count('**Independent practice:**')==len(course['topics'])
        assert text.count('**Transfer:**')==len(course['topics'])
        for topic in course['topics']:assert topic['id'] in text
        assert 'learner_id' not in course


@pytest.mark.parametrize('bad',[None,False,[],{}, {'courses':False}, {'courses':['wrong']}])
def test_invalid_base_catalog_denied(bad):
    with pytest.raises(ValueError):family.merge_catalog(bad,FAMILY)


@pytest.mark.parametrize('which,value',[
 ('schema',False),('courses',None),('courses',[None,None]),
 ('id',[]),('id',{}),('id','other'),('mastery',True),
 ('topics',[]),('topic-id','other.x'),('topic-id',[]),
 ('title',''),('prerequisites',['not-known']),('prerequisites',[[]]),
])
def test_malformed_or_out_of_scope_family_denied(tmp_path,which,value):
    data=catalog()
    if which=='schema':data['schema_version']=value
    elif which=='courses':data['courses']=value
    elif which=='id':data['courses'][0]['id']=value
    elif which=='mastery':data['courses'][0]['mastery_automatic']=value
    elif which=='topics':data['courses'][0]['topics']=value
    else:
        key={'topic-id':'id','title':'title','prerequisites':'prerequisites'}[which]
        data['courses'][0]['topics'][0][key]=value
    with pytest.raises(ValueError):family.merge_catalog(base(),save(tmp_path,data))


def test_duplicate_course_refused_instead_of_adopting_existing_state():
    with pytest.raises(ValueError,match='Duplicate'):
        family.merge_catalog({'courses':[catalog()['courses'][0]]},FAMILY)


def test_duplicate_topic_refused(tmp_path):
    data=catalog();data['courses'][0]['topics'].append(data['courses'][0]['topics'][0])
    with pytest.raises(ValueError):family.merge_catalog(base(),save(tmp_path,data))


def test_parent_symlink_catalog_is_not_accepted(tmp_path):
    source=tmp_path/'source';source.mkdir();(source/'families.json').write_text(FAMILY.read_text())
    link=tmp_path/'link';symlink_to(link, source, target_is_directory=True)
    with pytest.raises(ValueError):family.merge_catalog(base(),link/'families.json')


def test_source_admin_dry_run_no_state_creation(tmp_path):
    expected=ROOT/'output/learner-workspaces/learning-hub'
    exists=expected.exists()
    plan=owner.build_plan(ROOT,expected,'learner-test')
    assert expected.exists()==exists
    assert plan['mastery_awarded'] is False and plan['existing_courses_modified'] is False
    assert {r['course_id'] for r in plan['sources']}==set(family.FAMILY_IDS)
    assert all(r['scope']=='authored-unverified' for r in plan['sources'])


@pytest.mark.parametrize('invalid',['../bad','',None,True])
def test_invalid_learner_identity_is_denied(invalid):
    with pytest.raises(ValueError):owner.build_plan(ROOT,ROOT/'output/learner-workspaces/learning-hub',invalid)


def test_owner_accepts_absolute_external_workspace_but_not_relative(tmp_path):
    plan=owner.build_plan(ROOT,tmp_path,'learner')
    assert plan['state_root']==str(tmp_path.absolute())
    with pytest.raises(ValueError,match='absolute'):
        owner.build_plan(ROOT,Path('relative/learner-state'),'learner')


def test_existing_owner_mismatch_prevents_both_course_writes():
    plan=owner.build_plan(ROOT,ROOT/'output/learner-workspaces/learning-hub','learner')
    hub=Mock();hub.resume.side_effect=[ValueError('Course is not initialized'),{'progress':{'learner_id':'someone-else'}}]
    with pytest.raises(ValueError,match='identity mismatch'):owner.apply_plan(plan,hub)
    hub.initialize.assert_not_called();hub.register_source.assert_not_called()


def test_owner_preflight_detects_source_drift_before_writes():
    plan=owner.build_plan(ROOT,ROOT/'output/learner-workspaces/learning-hub','learner')
    plan['sources'][1]['sha256']='0'*64
    hub=Mock();hub.resume.side_effect=ValueError('Course is not initialized')
    with pytest.raises(ValueError,match='changed'):owner.apply_plan(plan,hub)
    hub.initialize.assert_not_called();hub.register_source.assert_not_called()


def test_owner_registers_only_new_families_as_unverified():
    plan=owner.build_plan(ROOT,ROOT/'output/learner-workspaces/learning-hub','learner')
    hub=Mock();hub.resume.side_effect=ValueError('Course is not initialized')
    owner.apply_plan(plan,hub)
    assert hub.initialize.call_count==2 and hub.register_source.call_count==2
    for call in hub.register_source.call_args_list:
        assert call.args[0] in family.FAMILY_IDS
        assert call.kwargs['scope']=='authored-unverified'
        assert len(call.kwargs['expected_sha256'])==64
    hub.confirm_attempt.assert_not_called()
