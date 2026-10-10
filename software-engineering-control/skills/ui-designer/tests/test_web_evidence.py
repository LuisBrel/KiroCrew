"""Negative cases for candidate-bound frontend evidence; not browser execution."""
import copy
import hashlib
import importlib.util
from pathlib import Path

import pytest

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('web_evidence_under_test',ROOT/'scripts/verify_web_evidence.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def packet(tmp_path):
    artifact=tmp_path/'render.txt';artifact.write_text('illustrative test artifact, not a UI review')
    digest=hashlib.sha256(artifact.read_bytes()).hexdigest()
    return {'schema':'web-ui-evidence.v1','candidate_sha':'a'*40,'reviewer':'reviewer',
            'implementers':['implementer'],'checks':[
             {'id':check,'status':'PASS','candidate_sha':'a'*40,'rationale':'test fixture',
              'artifacts':[{'path':'render.txt','sha256':digest}]} for check in sorted(module.CHECKS)]}


def test_complete_packet_is_not_execution_or_wcag_certification(tmp_path):
    result=module.check_packet(packet(tmp_path),tmp_path)
    assert result['status']=='ready-for-independent-host-review'
    assert result['execution_authorized'] is False
    assert result['reviewer_identity_authenticated'] is False
    assert result['accessibility_certified'] is False


@pytest.mark.parametrize('status',['FAIL','UNKNOWN','NOT_RUN','N/A'])
def test_incomplete_or_failed_check_blocks_readiness(tmp_path,status):
    data=packet(tmp_path);data['checks'][0]['status']=status
    assert module.check_packet(data,tmp_path)['status']=='blocked'


def test_stale_candidate_is_blocked(tmp_path):
    data=packet(tmp_path);data['checks'][0]['candidate_sha']='b'*40
    assert module.check_packet(data,tmp_path)['status']=='blocked'


def test_missing_retained_artifact_is_blocked(tmp_path):
    data=packet(tmp_path);data['checks'][0]['artifacts']=[]
    assert module.check_packet(data,tmp_path)['status']=='blocked'


def test_modified_artifact_is_blocked(tmp_path):
    data=packet(tmp_path);(tmp_path/'render.txt').write_text('different')
    assert module.check_packet(data,tmp_path)['status']=='blocked'


@pytest.mark.parametrize('reviewer',['implementer',' implementer','implementer ','',None,[], 'review\nname'])
def test_self_review_and_invalid_id_are_refused(tmp_path,reviewer):
    data=packet(tmp_path);data['reviewer']=reviewer
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


@pytest.mark.parametrize('path',['../outside','/etc/passwd','C:\\outside','http://example.com','',None,[], './render.txt','a//render.txt'])
def test_unusable_artifact_paths_are_refused(tmp_path,path):
    data=packet(tmp_path);data['checks'][0]['artifacts'][0]['path']=path
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


def test_symlink_does_not_escape_evidence_root(tmp_path):
    data=packet(tmp_path)
    try:
        (tmp_path/'alias').symlink_to(tmp_path/'render.txt')
    except OSError as exc:  # Windows without the symlink privilege (WinError 1314)
        pytest.skip(f'cannot create a symlink on this host: {exc}')
    data['checks'][0]['artifacts'][0]['path']='alias'
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


@pytest.mark.parametrize('key,value', [('status',[]),('status',{}),('id',[]),('id','other'),
 ('rationale',None),('artifacts',False),('artifacts',[{}])])
def test_malformed_checks_are_explicit_errors(tmp_path,key,value):
    data=packet(tmp_path);data['checks'][0][key]=value
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


def test_duplicate_check_is_rejected(tmp_path):
    data=packet(tmp_path);data['checks'][1]=copy.deepcopy(data['checks'][0])
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


def test_oversized_artifact_is_rejected(tmp_path):
    data=packet(tmp_path)
    with (tmp_path/'render.txt').open('wb') as stream:stream.truncate(21*1024*1024)
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


@pytest.mark.parametrize('field',['reviewer','implementers'])
@pytest.mark.parametrize('control',['\u200b','\x7f','\ud800'])
def test_hidden_identity_controls_cannot_bypass_review_comparison(tmp_path,field,control):
    data=packet(tmp_path);data[field]='review'+control if field=='reviewer' else ['author'+control]
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)


def test_duplicate_author_identity_is_refused(tmp_path):
    data=packet(tmp_path);data['implementers']=['same','same']
    with pytest.raises(ValueError):module.check_packet(data,tmp_path)
