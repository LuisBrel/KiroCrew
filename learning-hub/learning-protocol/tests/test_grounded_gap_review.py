import copy
import json
import subprocess
import sys
from pathlib import Path
import pytest
from tools.gap_review import prepare,validate_response,write_job,inventory,VERSION
from tools.claim_evidence import stable_hash


def course():
    return {'meta':{'course_name':'Fixture'},'units':[{'number':'1','title':'Basics',
        'sections':[{'number':'1.1','title':'Concept','summary':'A short summary.'},
                    {'number':'1.2','title':'Practice','explanation':'An authored explanation.'}]}]}


def reply(packet):
    return {'request_id':packet['request_id'],'content_sha256':packet['content_sha256'],
        'reviewer':'test authoring host','findings':[{'gap_id':t['id'],'disposition':'needs_source',
            'rationale':'Read the source before supplying missing factual material.',
            'proposed_change':'','basis':'unresolved','source_ids':[],'new_sources':[],
            'assumptions':[],'acceptance_checks':[]} for t in packet['tasks']], 'additional_gaps':[]}


def test_request_is_bounded_repeatable_and_does_not_change_course():
    p=course();before=copy.deepcopy(p);a=prepare(p,limit=3);b=prepare(p,limit=3)
    assert a==b and p==before and len(a['tasks'])==3
    assert a['mode']=='source_only' and a['tasks'][0]['kind']=='model_blind_spot_check'
    assert all(len(t['target_excerpt'])<=1800 for t in a['tasks'])


@pytest.mark.parametrize('limit,offset',[(0,0),(25,0),(True,0),(2,-1),(2,9999)])
def test_invalid_batch_bounds_fail(limit,offset):
    with pytest.raises(ValueError):prepare(course(),limit=limit,offset=offset)


def test_paging_does_not_drop_a_task_to_insert_the_blind_spot_review():
    p=course();expected={t['id'] for t in inventory(p)['issues']};seen=[];offset=0
    while True:
        page=prepare(p,limit=2,offset=offset);seen.extend(t['id'] for t in page['tasks'])
        offset=page['batch']['next_offset']
        if offset is None:break
    assert set(seen)==expected and len(seen)==len(set(seen))


def test_explicit_research_authorization_is_preserved():
    a=prepare(course(),research_authorization='User requested outside research.')
    assert a['mode']=='verified_expansion' and a['research_authorization']


def test_stored_source_only_policy_is_not_upgraded_by_a_stray_note():
    p=course();p['grounding']={'policy':{'mode':'source_only','authorization':'old note'}}
    a=prepare(p)
    assert a['mode']=='source_only'


def test_valid_response_is_only_a_proposal_and_leaves_source_unchanged():
    p=course();before=copy.deepcopy(p);request=prepare(p);response=reply(request)
    r=validate_response(p,request,response)
    assert r['status']=='proposal_received_not_applied' and p==before
    assert not r['content_changed'] and not r['mastery_changed'] and not r['claims_verified']


@pytest.mark.parametrize('mutation',['course','evidence','request','response'])
def test_stale_or_tampered_review_rejected(mutation):
    p=course();req=prepare(p);res=reply(req)
    if mutation=='course':p['units'][0]['sections'][0]['summary']='Changed'
    if mutation=='evidence':p['grounding']={'changed':True}
    if mutation=='request':req['mode']='verified_expansion'
    if mutation=='response':res['request_id']='REVIEW-wrong'
    with pytest.raises(ValueError):validate_response(p,req,res)


@pytest.mark.parametrize('mutation',['missing','duplicate','unknown_source','foreign_research','self_approve','code','inference_without_assumptions'])
def test_response_cannot_skip_gaps_forge_support_or_escalate(mutation):
    p=course();req=prepare(p);res=reply(req);f=res['findings'][0]
    if mutation=='missing':res['findings'].pop()
    elif mutation=='duplicate':res['findings'][1]=copy.deepcopy(f)
    elif mutation=='unknown_source':f['source_ids']=['made-up-source']
    elif mutation=='foreign_research':f['basis']='researched_candidate'
    elif mutation=='self_approve':res['approved']=True
    elif mutation=='code':f['execute']='touch private-file'
    else:f['basis']='inference'
    with pytest.raises(ValueError):validate_response(p,req,res)


def test_proposal_requires_an_acceptance_plan():
    p=course();req=prepare(p);res=reply(req);f=res['findings'][0]
    f.update(disposition='proposed_improvement',proposed_change='Add a tiny changed-input task.')
    with pytest.raises(ValueError):validate_response(p,req,res)
    f['acceptance_checks']=['Check answer against an independent worked example.']
    assert validate_response(p,req,res)['status']=='proposal_received_not_applied'


def test_new_detected_gap_must_name_existing_sections():
    p=course();req=prepare(p);res=reply(req)
    res['additional_gaps']=[{'title':'Missing transfer','rationale':'Only a definition is present.',
        'section_ids':['404'],'verification_needed':'Inspect a changed task.'}]
    with pytest.raises(ValueError):validate_response(p,req,res)
    res['additional_gaps'][0]['section_ids']=['1.1']
    assert validate_response(p,req,res)['new_gap_proposals']==1


def test_changed_request_archives_the_old_response_safely(tmp_path):
    p=course();first=write_job(p,None,tmp_path)
    (tmp_path/'gap-review-response.json').write_text(json.dumps(reply(first)))
    p['units'][0]['sections'][0]['summary']='A changed lesson'
    second=write_job(p,None,tmp_path)
    assert second['request_id']!=first['request_id']
    assert not (tmp_path/'gap-review-response.json').exists()
    assert len(list((tmp_path/'history').glob('*/gap-review-response.json')))==1


def test_external_working_directory_cli_round_trip(tmp_path):
    script=Path(__file__).resolve().parents[1]/'tools/gap_review.py'
    contract=tmp_path/'course.json';contract.write_text(json.dumps(course()))
    run=subprocess.run([sys.executable,str(script),'prepare',str(contract),'--out',str(tmp_path/'job')],
        cwd=tmp_path,text=True,capture_output=True)
    assert run.returncode==0,run.stderr
    packet=json.loads((tmp_path/'job/gap-review-request.json').read_text())
    response=tmp_path/'reply.json';response.write_text(json.dumps(reply(packet)))
    run=subprocess.run([sys.executable,str(script),'validate-response',str(contract),
        '--request',str(tmp_path/'job/gap-review-request.json'),'--response',str(response),'--out',str(tmp_path/'receipt.json')],cwd=tmp_path,text=True,capture_output=True)
    assert run.returncode==0,run.stderr


def test_real_host_review_is_bound_to_the_pre_correction_snapshot():
    from tools.claim_evidence import content_hash
    root=Path(__file__).resolve().parents[1]
    folder=root/'knowledge/completeness/gap-review-session-20260906'
    request=json.loads((folder/'request.json').read_text());response=json.loads((folder/'response.json').read_text())
    current=json.loads((root/'input/python_zero_to_ml_ai/study_package.json').read_text())
    with pytest.raises(ValueError):validate_response(current,request,response)
    # Later edits (including code layout) must not rewrite the historical request.
    receipt=json.loads((folder/'receipt.json').read_text())
    assert receipt['request_id']==request['request_id']
    assert receipt['response_sha256']==stable_hash(response)
    assert receipt['findings_received']==12 and not receipt['claims_verified']


def test_reviewed_fare_oracle_rejects_boolean_and_noninteger_input():
    def fare(stops):
        if type(stops) is not int or not 0<=stops<=50:return 'invalid'
        return 200+50*max(stops-2,0)
    cases=[(0,200),(2,200),(3,250),(5,350),(50,2600),(-1,'invalid'),
           (1.5,'invalid'),('3','invalid'),(True,'invalid')]
    assert [fare(x) for x,_ in cases]==[y for _,y in cases]
    root=Path(__file__).resolve().parents[1]
    p=json.loads((root/'input/python_zero_to_ml_ai/study_package.json').read_text())
    task=p['units'][0]['sections'][0]['practice_problems'][1]
    assert '200 cents' in task['problem'] and '50 -> 2600' in task['answer']
