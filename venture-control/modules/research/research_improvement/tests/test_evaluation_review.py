from pathlib import Path
import copy,math,sys
import pytest
sys.path.insert(0,str(Path(__file__).parents[1]))
import evaluation_review as E


def test_alpha_budget_is_summable():
    spent=sum(E.alpha_for_generation(i) for i in range(10000))
    assert 0.0499<spent<0.05
    assert E.alpha_for_generation(1)<E.alpha_for_generation(0)


def test_holm_stops_at_first_non_rejection():
    report=E.sequential_review({'weak':.4,'strong':.0001,'also_strong':.001},0)
    assert report['rejected_null_hypotheses']==['strong','also_strong']
    assert report['promotion_authorized'] is False
    assert report['generation_reuse_prevented'] is False

@pytest.mark.parametrize('value',[True,-1,float('nan'),float('inf'),'0.05',None])
def test_bad_pvalue_is_not_a_good_score(value):
    with pytest.raises(E.Invalid):E.sequential_review({'test':value},0)

@pytest.mark.parametrize('value',[-1,True,1.5,'0',1000001])
def test_generation_is_strict(value):
    with pytest.raises(E.Invalid):E.alpha_for_generation(value)


def design():
    return [{'system':'candidate','seed':seed,'order':order,'score':score}
            for seed in (7,11) for order,score in [('default',.8),('reversed',.4)]]


def test_seed_order_gap_visible():
    report=E.order_review(design())
    assert report['worst_order_gap']==pytest.approx(.4)
    assert report['mean']==pytest.approx(.6)
    assert report['promotion_authorized'] is False


def test_incomplete_grid_and_duplicate_results_are_rejected():
    with pytest.raises(E.Invalid):E.order_review(design()[:-1])
    with pytest.raises(E.Invalid):E.order_review(design()+[design()[0]])


def pairs():
    arm={k:'a'*64 for k in E.MATCH_FIELDS}
    arm.update(tokens_sha256='b'*64,elapsed_seconds=2.,output_tokens=32,instrumented=False)
    return [{'pair_id':str(i),'baseline':copy.deepcopy(arm),'candidate':{**arm,'elapsed_seconds':1.}}
            for i in range(2)]


def test_matched_ratio_is_evidence_not_promotion():
    report=E.paired_timing(pairs())
    assert report['geometric_mean_speed_ratio']==pytest.approx(2.)
    assert report['aggregate_time_ratio']==pytest.approx(2.)
    assert report['hardware_result_authenticated'] is report['promotion_authorized'] is False

@pytest.mark.parametrize('field',sorted(E.MATCH_FIELDS|{'tokens_sha256','output_tokens','instrumented'}))
def test_unmatched_or_instrumented_timing_cannot_pass(field):
    rows=pairs();rows[0]['candidate'][field]=True if field=='instrumented' else 12 if field=='output_tokens' else 'c'*64
    with pytest.raises(E.Invalid):E.paired_timing(rows)


def test_no_synthetic_speed_from_zero_or_nan_duration():
    for v in (0,-1,True,float('nan')):
        rows=pairs();rows[0]['candidate']['elapsed_seconds']=v
        with pytest.raises(E.Invalid):E.paired_timing(rows)


def test_no_duplicate_pair_cherry_pick():
    rows=pairs();rows[1]['pair_id']=rows[0]['pair_id']
    with pytest.raises(E.Invalid):E.paired_timing(rows)
