"""Actual offline code, synthetic traces only; no host/model/cloud calls."""
import copy
import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SPEC = importlib.util.spec_from_file_location('tested_replay', ROOT / 'replay.py')
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)


def node(nid, parent, order, score, status='pass', cost=1):
    return dict(id=nid, parent=parent, order=order, score=score, status=status, cost_units=cost)


def trace(tid='dev', split='development'):
    return dict(schema='venture.recorded-discovery.v1', id=tid, task_family=tid+'-family', split=split,
                context={k:'a'*64 for k in R.CONTEXT_FIELDS},
                provenance=dict(kind='synthetic', native_run_id=None, artifact_ref=None),
                nodes=[node('root',None,0,.1),node('a','root',0,.8),node('b','root',1,.3),
                       node('a1','a',0,.9),node('b1','b',0,.4)])


def packet():
    dev, hold = trace(), trace('hold', 'held-out')
    for n, score in zip(hold['nodes'], [.1,.2,.95,.21,.97]): n['score'] = score
    return dict(schema='venture.replay-study.v1', incumbent_policy='breadth-first',max_evaluations=2,traces=[dev,hold])


def test_bfs_dfs_and_best_parent_consume_only_recorded_branches():
    t = trace()
    assert R.replay(t,'breadth-first',2)['evaluated_nodes']==['a','b']
    assert R.replay(t,'depth-first',2)['evaluated_nodes']==['a','a1']
    assert R.replay(t,'best-observed-parent',2)['evaluated_nodes']==['a','a1']


def test_development_winner_can_regress_on_held_out_data_without_promotion():
    out = R.study(packet())
    assert out['selected_policy'] == 'depth-first'
    assert out['development']['depth-first']['mean_family_score'] > out['development']['breadth-first']['mean_family_score']
    assert out['held_out_mean_difference'] == pytest.approx(-.74)
    assert out['recorded_holdout_regression'] is True
    assert all(out[k] is False for k in ('promotion_authorized','live_execution','artifact_saved','provenance_authenticated'))


def test_input_is_not_modified():
    value=packet();original=copy.deepcopy(value);R.study(value)
    assert value==original


def test_heldout_scores_cannot_select_the_policy():
    value=packet();first=R.study(value)
    for n in value['traces'][1]['nodes']: n['score']=.99
    after=R.study(value)
    assert first['selected_policy']==after['selected_policy']=='depth-first'
    assert first['development']==after['development']


def test_incumbent_wins_a_development_tie():
    value=packet();value['max_evaluations']=1;value['incumbent_policy']='best-observed-parent'
    assert R.study(value)['selected_policy']=='best-observed-parent'


@pytest.mark.parametrize('policy',R.POLICIES)
def test_unobserved_scores_status_cost_and_descendants_do_not_rank_first_action(policy):
    t=trace();base=R.replay(t,policy,1)['evaluated_nodes']
    t['nodes'][2].update(score=1,cost_units=9000000)
    t['nodes'].append(node('b99','b',1,1))
    t['nodes'][3].update(status='fail',score=None)
    assert R.replay(t,policy,1)['evaluated_nodes']==base==['a']


@pytest.mark.parametrize('policy',R.POLICIES)
def test_own_unknown_outcome_is_not_used_until_selected(policy):
    t=trace();before=R.replay(t,policy,2)['evaluated_nodes']
    t['nodes'][3]['score']=.01
    assert R.replay(t,policy,2)['evaluated_nodes']==before


def test_generation_order_not_input_serialization_or_id_spelling_orders_actions():
    t=trace();expected=R.replay(t,'breadth-first',4)['evaluated_nodes'];t['nodes'].reverse()
    assert R.replay(t,'breadth-first',4)['evaluated_nodes']==expected
    for n in t['nodes']:
        if n['id']=='b': n['id']='0-very-attractive'
        if n['parent']=='b': n['parent']='0-very-attractive'
    assert R.replay(t,'breadth-first',1)['evaluated_nodes']==['a']


def test_failed_candidate_can_be_a_stepping_stone_but_not_a_champion():
    t=trace();t['nodes'][1].update(status='fail',score=None)
    result=R.replay(t,'depth-first',2)
    assert result['best_recorded_node']=='a1' and result['recorded_best_score']==.9


def test_unknown_is_visible_in_single_replay_and_blocks_policy_selection():
    t=trace();t['nodes'][1].update(status='unknown',score=None)
    assert R.replay(t,'breadth-first',1)['unknown_evaluations']==['a']
    p=packet();p['traces'][0]=t
    with pytest.raises(R.ReplayError,match='incomplete'):R.study(p)


def test_only_selected_recorded_cost_is_charged_and_original_collection_is_not_free():
    out=R.replay(trace(),'depth-first',2)
    assert out['selected_recorded_cost_units']==2 and out['original_collection_cost_units']==5
    assert out['prospective_score'] is None


@pytest.mark.parametrize('bad',[None,True,0,'text',[],{}, {'nodes':[]}])
def test_trace_wrong_shapes(bad):
    with pytest.raises(R.ReplayError):R.validate_trace(bad)


@pytest.mark.parametrize('field,bad',[
 ('id',''),('id','A'),('id','a\n'),('id','a\u200b'),('id',[]),('id','a'*129),
 ('parent',''),('parent','../x'),('order',True),('order',-1),('order',2001),
 ('status',[]),('status','PASS'),('score',True),('score',-1),('score',1.1),
 ('score',float('nan')),('score',float('inf')),('score',None),
 ('cost_units',-1),('cost_units',True),('cost_units','1'),('cost_units',float('nan')),
])
def test_node_fields_are_exact_finite_and_bounded(field,bad):
    t=trace();t['nodes'][1][field]=bad
    with pytest.raises(R.ReplayError):R.validate_trace(t)


@pytest.mark.parametrize('problem',['unknown-parent','cycle','two-roots','no-root','duplicate','same-ordinal','extra-key','unknown-scored','root-fail'])
def test_invalid_graph_or_outcome_fails_closed(problem):
    t=trace()
    if problem=='unknown-parent':t['nodes'][1]['parent']='absent'
    if problem=='cycle':t['nodes'][1]['parent']='a1'
    if problem=='two-roots':t['nodes'][1]['parent']=None
    if problem=='no-root':t['nodes'][0]['parent']='a'
    if problem=='duplicate':t['nodes'].append(copy.deepcopy(t['nodes'][0]))
    if problem=='same-ordinal':t['nodes'][2]['order']=0
    if problem=='extra-key':t['nodes'][1]['approved']=True
    if problem=='unknown-scored':t['nodes'][1]['status']='unknown'
    if problem=='root-fail':t['nodes'][0].update(status='fail',score=None)
    with pytest.raises(R.ReplayError):R.validate_trace(t)


@pytest.mark.parametrize('bad',[False,0,-1,1001,1.0,None,'all'])
def test_evaluation_budget_must_be_a_bounded_integer(bad):
    with pytest.raises(R.ReplayError):R.replay(trace(),'breadth-first',bad)


@pytest.mark.parametrize('bad',[None,[],{},'shell-command','__import__','best-future-score'])
def test_no_arbitrary_policy_execution(bad):
    with pytest.raises(R.ReplayError):R.replay(trace(),bad,1)


@pytest.mark.parametrize('key',sorted(R.CONTEXT_FIELDS))
def test_all_context_changes_refuse_pooled_study(key):
    p=packet();p['traces'][1]['context'][key]='b'*64
    with pytest.raises(R.ReplayError,match='contexts'):R.study(p)


def test_task_family_and_relabelled_outcome_leakage_rejected():
    p=packet();p['traces'][1]['task_family']=p['traces'][0]['task_family']
    with pytest.raises(R.ReplayError,match='leakage'):R.study(p)
    p=packet();p['traces'][1]['nodes']=copy.deepcopy(p['traces'][0]['nodes'])
    with pytest.raises(R.ReplayError,match='relabell'):R.study(p)


@pytest.mark.parametrize('problem',['missing-dev','missing-held','duplicate-id','invalid-schema','bad-split','too-few','bad-context','claimed-auth','synthetic-native-ref'])
def test_study_and_provenance_invariants(problem):
    p=packet()
    if problem=='missing-dev':p['traces'][0]['split']='held-out'
    if problem=='missing-held':p['traces'][1]['split']='development'
    if problem=='duplicate-id':p['traces'][1]['id']='dev'
    if problem=='invalid-schema':p['schema']='other'
    if problem=='bad-split':p['traces'][0]['split']=[]
    if problem=='too-few':p['traces']=p['traces'][:1]
    if problem=='bad-context':p['traces'][0]['context']['prompt_sha256']='main'
    if problem=='claimed-auth':p['traces'][0]['provenance']['kind']='authenticated'
    if problem=='synthetic-native-ref':p['traces'][0]['provenance']['native_run_id']='not-real'
    with pytest.raises(R.ReplayError):R.study(p)


def test_real_export_ids_are_retained_as_unverified_not_authenticated():
    p=packet()
    for t in p['traces']:
        t['provenance']=dict(kind='unverified-export',native_run_id='test-run-'+t['id'],artifact_ref=dict(id='test-artifact',version=1))
    result=R.study(p)
    assert result['provenance_authenticated'] is False


def test_deep_recorded_tree_uses_iterative_validation():
    t=trace();t['nodes']=[node('n0',None,0,.1)]+[node('n'+str(i),'n'+str(i-1),0,.2) for i in range(1,1900)]
    result=R.replay(t,'depth-first',1000)
    assert len(result['evaluated_nodes'])==1000


def test_whole_family_weight_is_not_number_of_repeated_runs():
    p=packet();extra=copy.deepcopy(p['traces'][0]);extra['id']='same-family-repeat';extra['nodes'][3]['score']=.7
    p['traces'].append(extra)
    report=R.study(p)
    assert report['development']['depth-first']['mean_family_score']==pytest.approx(.85)


def test_input_and_count_bounds(monkeypatch):
    monkeypatch.setattr(R,'MAX_NODES',2)
    with pytest.raises(R.ReplayError):R.validate_trace(trace())
    monkeypatch.setattr(R,'MAX_NODES',2000);monkeypatch.setattr(R,'MAX_TOTAL_NODES',3)
    with pytest.raises(R.ReplayError):R.study(packet())
    monkeypatch.setattr(R,'MAX_BYTES',10)
    with pytest.raises(R.ReplayError):R.canonical({'text':'large'*10})


@pytest.mark.parametrize('bad',['{"a":1,"a":2}','{"x":NaN}','{"x":Infinity}','broken','['])
def test_file_json_errors_are_explicit(tmp_path,bad):
    p=tmp_path/'input.json';p.write_text(bad)
    with pytest.raises(R.ReplayError):R.load(p)


def test_file_symlinks_fifo_and_missing_path_do_not_run(tmp_path):
    actual=tmp_path/'actual.json';actual.write_text(json.dumps(packet()))
    link=tmp_path/'link.json'
    try:link.symlink_to(actual)
    except OSError as exc:
        if getattr(exc,'winerror',None)==1314:pytest.skip('this Windows account cannot create symlinks (WinError 1314)')
        raise
    if not hasattr(os,'mkfifo'):pytest.skip('named pipes need POSIX mkfifo')
    with pytest.raises(R.ReplayError):R.load(link)
    fifo=tmp_path/'fifo';os.mkfifo(fifo)
    with pytest.raises(R.ReplayError):R.load(fifo)
    with pytest.raises(OSError):R.load(tmp_path/'missing')


def test_cli_no_model_or_artifact_effects(tmp_path,capsys):
    p=tmp_path/'study.json';p.write_text(json.dumps(packet()))
    before=p.read_bytes()
    assert R.main(['--study',str(p)])==0
    out=json.loads(capsys.readouterr().out)
    assert out['promotion_authorized'] is out['live_execution'] is out['artifact_saved'] is False
    assert list(tmp_path.iterdir())==[p] and p.read_bytes()==before
    assert R.main(['--study',str(tmp_path/'missing')])==2
    assert json.loads(capsys.readouterr().out)['status']=='blocked-invalid-input'
